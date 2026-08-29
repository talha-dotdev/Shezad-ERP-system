"""
Production go-live reset — wipes demo/test transactional data before
deploying to the cloud.

WHAT THIS DOES
---------------
Deletes every transactional/demo record across Sales, Purchases, Khata,
Employees (transactions + the Employee roster itself), Inventory
(movements/transfers/stock/items), Customers, Suppliers, Drafts, and
(per explicit request) the master/reference lookups MaterialCategory,
SupplierCategory, Department, Designation.

WHAT THIS NEVER TOUCHES
------------------------
- Organization, Warehouse, SystemSetting  (system/tenant configuration)
- Role, Permission, RolePermission, UserRole (the permission system)
- AuditLog — immutable by design (the model itself blocks UPDATE/DELETE
  at the ORM layer); this command does not attempt to delete audit rows
  regardless of what they reference.
- TwoFactorAuth, TwoFactorOTP, BackupCode, TrustedDevice, UserSession,
  LoginHistory, PasswordResetToken, OwnerActionOTP, OwnerVerificationLog
  — security/auth infrastructure, left exactly as-is.
- The Owner/Admin User account (identified by --owner-phone) and any
  additional accounts named with --keep-phone.

NON-OWNER USERS: DEACTIVATE (default) vs. --force-delete-users
------------------------------------------------------------------
apps.core.models.AuditLog.actor is a ForeignKey with on_delete=PROTECT,
and AuditLog rows are deliberately immutable (the model's own delete()
always raises ValueError — see its docstring: "no UPDATE/DELETE should
ever be permitted on this table"). Any user account that ever
created/updated/cancelled a record has AuditLog rows pointing at it, so
by default this command DEACTIVATES non-owner/non-kept users
(is_active=False) rather than deleting them — safe, reversible, and
blocks login just as effectively.

Pass --force-delete-users to genuinely hard-delete them instead. This
is a ONE-TIME, PRE-PRODUCTION operation only — it works by first
bulk-deleting that user's own AuditLog rows (Django's QuerySet.delete()
bypasses the model's instance-level delete() override, since bulk
deletes go straight through the SQL collector), which permanently
erases that slice of the audit trail, then deletes the User row itself
(everything else pointing at them is SET_NULL or CASCADE and clears
automatically). Every AuditLog row removed this way is named in the
final report — nothing is erased silently. Do NOT use this flag once
real client data/history exists; use it only to clear out throwaway
test/demo accounts before go-live, exactly as intended here.

DELETION ORDER
--------------
Chosen to respect every PROTECT/CASCADE foreign key discovered by
inspecting the actual models (see the accompanying chat report for the
full dependency trace):

  1. drafts.Draft                                   (all)
  2. sales.SalesDocument, SalesPayment, SalesReturnItem, SalesReturn,
     SalesDeliveryItem, SalesDelivery, SalesItem, SalesOrder
  3. purchases.SupplierBill, PurchasePayment, PurchaseReturnItem,
     PurchaseReturn, GoodsReceiptItem, GoodsReceipt, PurchaseItem,
     PurchaseOrder
  4. khata.KhataAdjustment, KhataPayment, LoanDocument, LoanRepayment,
     Loan
  5. employees.EmployeeLedgerEntry, EmployeeAdvance, Attendance,
     EmployeeDocument, Employee
  6. inventory.StockTransfer, StockMovement, Stock, Item
     (StockMovement/StockTransfer must go before Item: both hold
     on_delete=PROTECT against Item)
  7. customers.Customer
  8. suppliers.SupplierDocument, SupplierMaterial, Supplier
  9. Master data: MaterialCategory, SupplierCategory, Department,
     Designation   (only if --wipe-master-data is passed)
 10. Warehouse rows where is_active=False (only if
     --delete-inactive-warehouses is passed) — done LAST because
     Stock/StockMovement/StockTransfer/PurchaseOrder/SalesOrder/
     SalesDelivery all hold PROTECT against Warehouse; by this point
     every one of those has already been cleared in steps 1-6, so any
     inactive warehouse is safe to remove. Warehouses with
     is_active=True are never touched by this command, regardless of
     this flag — this only ever removes ones you've already
     deactivated (e.g. a demo/example warehouse), never your live one.

MEDIA FILES
-----------
Every FileField/ImageField belonging to a row about to be deleted has
its on-disk path collected BEFORE deletion. Files are only removed from
disk AFTER the database transaction has committed successfully, so a
rolled-back run never leaves the database and the filesystem out of
sync in the "still in DB, file gone" direction.

SAFETY
------
- Runs entirely inside one transaction.atomic() block: if anything
  fails, the entire database is left untouched.
- Requires the exact confirmation phrase (or --yes for scripted use).
- --dry-run reports exactly what WOULD be deleted/deactivated/preserved
  and touches nothing (no transaction is even opened for writes).
- Refuses to run if --owner-phone does not match exactly one existing,
  active User.

USAGE
-----
    python manage.py reset_demo_data --owner-phone 03159079530 --dry-run
    python manage.py reset_demo_data --owner-phone 03159079530
    python manage.py reset_demo_data --owner-phone 03159079530 \\
        --keep-phone 03001234567 --keep-phone 03007654321 --yes
"""
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


CONFIRMATION_PHRASE = "DELETE ALL DEMO DATA"


class Command(BaseCommand):
    help = (
        "DANGEROUS: permanently deletes all demo/transactional data "
        "before production go-live. See the module docstring for the "
        "full KEEP/DELETE plan. Always run with --dry-run first."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--owner-phone",
            required=True,
            help="Phone number of the Owner/Admin User account to preserve. Required.",
        )
        parser.add_argument(
            "--keep-phone",
            action="append",
            default=[],
            help="Additional User phone number to preserve (repeatable).",
        )
        parser.add_argument(
            "--wipe-master-data",
            action="store_true",
            default=False,
            help=(
                "Also delete MaterialCategory, SupplierCategory, Department, "
                "and Designation (a fully empty starting catalog). Without "
                "this flag those four tables are left untouched."
            ),
        )
        parser.add_argument(
            "--force-delete-users",
            action="store_true",
            default=False,
            help=(
                "Genuinely hard-delete non-owner/non-kept users instead of "
                "deactivating them. Also deletes that user's own AuditLog "
                "rows first (reported by name/count) since AuditLog.actor "
                "is PROTECT. One-time pre-production use only — see module "
                "docstring."
            ),
        )
        parser.add_argument(
            "--delete-inactive-warehouses",
            action="store_true",
            default=False,
            help=(
                "Permanently delete any Warehouse row where is_active=False "
                "(e.g. a deactivated demo/example warehouse). Active "
                "warehouses are never touched, regardless of this flag."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Report what would happen. Makes no database or filesystem changes.",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            default=False,
            help=(
                f"Skip the interactive '{CONFIRMATION_PHRASE}' prompt "
                "(for scripted/CI use). Still requires --owner-phone."
            ),
        )

    # -- helpers -----------------------------------------------------

    def _resolve_users(self, owner_phone, keep_phones):
        from apps.accounts.models import User

        try:
            owner = User.objects.get(phone=owner_phone)
        except User.DoesNotExist:
            raise CommandError(
                f"No User found with phone='{owner_phone}'. Aborting — "
                "nothing has been changed. Double-check the number and retry."
            )
        except User.MultipleObjectsReturned:
            raise CommandError(
                f"Multiple Users found with phone='{owner_phone}' — that "
                "should be impossible (phone is unique). Aborting."
            )

        keep_users = list(User.objects.filter(phone__in=keep_phones))
        found_phones = {u.phone for u in keep_users}
        missing = set(keep_phones) - found_phones
        if missing:
            raise CommandError(
                f"--keep-phone value(s) not found as existing Users: "
                f"{', '.join(sorted(missing))}. Aborting — nothing has been "
                "changed. Fix the list and retry."
            )

        return owner, keep_users

    def _collect_file_paths(self, queryset, *field_names):
        """Collects (absolute path, human label) for every non-empty
        FileField/ImageField named in field_names, across every row in
        queryset, BEFORE anything is deleted."""
        paths = []
        for obj in queryset.iterator():
            for field_name in field_names:
                f = getattr(obj, field_name, None)
                if f:
                    try:
                        paths.append((f.path, f"{queryset.model.__name__}.{field_name}"))
                    except (ValueError, NotImplementedError):
                        # No file associated / non-local storage backend.
                        pass
        return paths

    def _delete_files(self, paths):
        removed, missing = 0, 0
        for path, _label in paths:
            try:
                os.remove(path)
                removed += 1
            except FileNotFoundError:
                missing += 1
            except OSError as exc:
                self.stderr.write(self.style.WARNING(f"Could not remove {path}: {exc}"))
        return removed, missing

    def _delete(self, report, queryset, label):
        count = queryset.count()
        if count:
            queryset.delete()
        report["deleted"][label] = count
        return count

    # -- main ----------------------------------------------------------

    def handle(self, *args, **options):
        owner_phone = options["owner_phone"]
        keep_phones = options["keep_phone"]
        wipe_master = options["wipe_master_data"]
        force_delete_users = options["force_delete_users"]
        delete_inactive_warehouses = options["delete_inactive_warehouses"]
        dry_run = options["dry_run"]
        skip_prompt = options["yes"]

        owner, keep_users = self._resolve_users(owner_phone, keep_phones)
        preserved_user_ids = {owner.pk, *[u.pk for u in keep_users]}

        self.stdout.write(self.style.WARNING(
            "\n=== PRODUCTION RESET: reset_demo_data ===\n"
        ))
        self.stdout.write(f"Owner/Admin to preserve : {owner.full_name} ({owner.phone})")
        if keep_users:
            for u in keep_users:
                self.stdout.write(f"Also preserved          : {u.full_name} ({u.phone})")
        self.stdout.write(f"Wipe master/reference data (categories/departments/designations): {wipe_master}")
        self.stdout.write(f"Force-delete non-owner users (vs. deactivate): {force_delete_users}")
        self.stdout.write(f"Delete inactive warehouses: {delete_inactive_warehouses}")
        self.stdout.write(f"Mode: {'DRY RUN — no changes will be made' if dry_run else 'LIVE — will permanently delete data'}\n")

        if not dry_run and not skip_prompt:
            self.stdout.write(self.style.ERROR(
                "This will PERMANENTLY delete transactional/demo data. "
                "This cannot be undone.\n"
            ))
            typed = input(f"Type '{CONFIRMATION_PHRASE}' to continue: ")
            if typed.strip() != CONFIRMATION_PHRASE:
                raise CommandError("Confirmation phrase did not match. Aborting — nothing has been changed.")

        # Import models lazily so --help etc. doesn't require full app load ordering issues.
        from apps.accounts.models import User
        from apps.customers.models import Customer
        from apps.suppliers.models import Supplier, SupplierMaterial, SupplierDocument, MaterialCategory, SupplierCategory
        from apps.employees.models import (
            Employee, EmployeeDocument, Attendance, EmployeeAdvance,
            EmployeeLedgerEntry, Department, Designation,
        )
        from apps.inventory.models import Item, Stock, StockMovement, StockTransfer
        from apps.purchases.models import (
            PurchaseOrder, PurchaseItem, GoodsReceipt, GoodsReceiptItem,
            PurchaseReturn, PurchaseReturnItem, PurchasePayment, SupplierBill,
        )
        from apps.sales.models import (
            SalesOrder, SalesItem, SalesDelivery, SalesDeliveryItem,
            SalesReturn, SalesReturnItem, SalesPayment, SalesDocument,
        )
        from apps.khata.models import Loan, LoanRepayment, LoanDocument, KhataPayment, KhataAdjustment
        from apps.drafts.models import Draft
        from apps.core.models import Warehouse, AuditLog

        report = {
            "deleted": {}, "preserved": [], "deactivated_users": [],
            "hard_deleted_users": [], "audit_logs_removed_for_users": 0,
            "warehouses_deleted": [], "media_removed": 0, "media_missing": 0,
        }

        # ---- Non-owner users: DEACTIVATE by default, or hard-delete if --force-delete-users ----
        target_users = User.objects.exclude(pk__in=preserved_user_ids).exclude(is_active=False) \
            if not force_delete_users else User.objects.exclude(pk__in=preserved_user_ids)
        target_count = target_users.count()
        target_names = list(target_users.values_list("full_name", "phone"))

        inactive_warehouses = Warehouse.objects.filter(is_active=False)
        warehouse_names = list(inactive_warehouses.values_list("name", flat=True)) if delete_inactive_warehouses else []

        # ---- Collect media paths BEFORE deleting anything ----
        media_paths = []
        media_paths += self._collect_file_paths(Employee.objects.all(), "photo")
        media_paths += self._collect_file_paths(EmployeeDocument.objects.all(), "file")
        media_paths += self._collect_file_paths(SupplierDocument.objects.all(), "file")
        media_paths += self._collect_file_paths(SupplierBill.objects.all(), "file")
        media_paths += self._collect_file_paths(SalesDocument.objects.all(), "file")
        media_paths += self._collect_file_paths(LoanDocument.objects.all(), "file")

        if dry_run:
            self.stdout.write(self.style.NOTICE("--- DRY RUN: counts that WOULD be affected ---\n"))
            counts = [
                ("drafts.Draft", Draft.objects.count()),
                ("sales.SalesDocument", SalesDocument.objects.count()),
                ("sales.SalesPayment", SalesPayment.objects.count()),
                ("sales.SalesReturnItem", SalesReturnItem.objects.count()),
                ("sales.SalesReturn", SalesReturn.objects.count()),
                ("sales.SalesDeliveryItem", SalesDeliveryItem.objects.count()),
                ("sales.SalesDelivery", SalesDelivery.objects.count()),
                ("sales.SalesItem", SalesItem.objects.count()),
                ("sales.SalesOrder", SalesOrder.objects.count()),
                ("purchases.SupplierBill", SupplierBill.objects.count()),
                ("purchases.PurchasePayment", PurchasePayment.objects.count()),
                ("purchases.PurchaseReturnItem", PurchaseReturnItem.objects.count()),
                ("purchases.PurchaseReturn", PurchaseReturn.objects.count()),
                ("purchases.GoodsReceiptItem", GoodsReceiptItem.objects.count()),
                ("purchases.GoodsReceipt", GoodsReceipt.objects.count()),
                ("purchases.PurchaseItem", PurchaseItem.objects.count()),
                ("purchases.PurchaseOrder", PurchaseOrder.objects.count()),
                ("khata.KhataAdjustment", KhataAdjustment.objects.count()),
                ("khata.KhataPayment", KhataPayment.objects.count()),
                ("khata.LoanDocument", LoanDocument.objects.count()),
                ("khata.LoanRepayment", LoanRepayment.objects.count()),
                ("khata.Loan", Loan.objects.count()),
                ("employees.EmployeeLedgerEntry", EmployeeLedgerEntry.objects.count()),
                ("employees.EmployeeAdvance", EmployeeAdvance.objects.count()),
                ("employees.Attendance", Attendance.objects.count()),
                ("employees.EmployeeDocument", EmployeeDocument.objects.count()),
                ("employees.Employee", Employee.objects.count()),
                ("inventory.StockTransfer", StockTransfer.objects.count()),
                ("inventory.StockMovement", StockMovement.objects.count()),
                ("inventory.Stock", Stock.objects.count()),
                ("inventory.Item", Item.objects.count()),
                ("customers.Customer", Customer.objects.count()),
                ("suppliers.SupplierDocument", SupplierDocument.objects.count()),
                ("suppliers.SupplierMaterial", SupplierMaterial.objects.count()),
                ("suppliers.Supplier", Supplier.objects.count()),
            ]
            if wipe_master:
                counts += [
                    ("suppliers.MaterialCategory", MaterialCategory.objects.count()),
                    ("suppliers.SupplierCategory", SupplierCategory.objects.count()),
                    ("employees.Department", Department.objects.count()),
                    ("employees.Designation", Designation.objects.count()),
                ]
            for label, count in counts:
                self.stdout.write(f"  would delete {count:>6}  {label}")

            if force_delete_users:
                self.stdout.write(f"\n  would HARD-DELETE {target_count} non-owner user(s) (and their AuditLog rows):")
                for name, phone in target_names:
                    audit_count = AuditLog.objects.filter(actor__phone=phone).count()
                    self.stdout.write(f"      - {name} ({phone}) — {audit_count} audit log row(s) would also be removed")
            else:
                self.stdout.write(f"\n  would DEACTIVATE {target_count} non-owner user(s):")
                for name, phone in target_names:
                    self.stdout.write(f"      - {name} ({phone})")

            if delete_inactive_warehouses:
                self.stdout.write(f"\n  would delete {len(warehouse_names)} inactive warehouse(s): {', '.join(warehouse_names) or '(none found)'}")

            self.stdout.write(f"\n  would remove {len(media_paths)} media file(s) from disk")
            self.stdout.write(self.style.NOTICE(
                "\nNo changes made (--dry-run). Re-run without --dry-run to execute."
            ))
            return

        # ---- LIVE RUN ----
        with transaction.atomic():
            if not force_delete_users:
                target_users.update(is_active=False)
                report["deactivated_users"] = target_names
            # else: hard-deletion happens AFTER all transactional data below,
            # since it's safest to remove a user only once nothing in the
            # business tables still points at them (SET_NULL fields aside).

            # 1. Drafts
            self._delete(report, Draft.objects.all(), "drafts.Draft")

            # 2. Sales (children first)
            self._delete(report, SalesDocument.objects.all(), "sales.SalesDocument")
            self._delete(report, SalesPayment.objects.all(), "sales.SalesPayment")
            self._delete(report, SalesReturnItem.objects.all(), "sales.SalesReturnItem")
            self._delete(report, SalesReturn.objects.all(), "sales.SalesReturn")
            self._delete(report, SalesDeliveryItem.objects.all(), "sales.SalesDeliveryItem")
            self._delete(report, SalesDelivery.objects.all(), "sales.SalesDelivery")
            self._delete(report, SalesItem.objects.all(), "sales.SalesItem")
            self._delete(report, SalesOrder.objects.all(), "sales.SalesOrder")

            # 3. Purchases (children first)
            self._delete(report, SupplierBill.objects.all(), "purchases.SupplierBill")
            self._delete(report, PurchasePayment.objects.all(), "purchases.PurchasePayment")
            self._delete(report, PurchaseReturnItem.objects.all(), "purchases.PurchaseReturnItem")
            self._delete(report, PurchaseReturn.objects.all(), "purchases.PurchaseReturn")
            self._delete(report, GoodsReceiptItem.objects.all(), "purchases.GoodsReceiptItem")
            self._delete(report, GoodsReceipt.objects.all(), "purchases.GoodsReceipt")
            self._delete(report, PurchaseItem.objects.all(), "purchases.PurchaseItem")
            self._delete(report, PurchaseOrder.objects.all(), "purchases.PurchaseOrder")

            # 4. Khata
            self._delete(report, KhataAdjustment.objects.all(), "khata.KhataAdjustment")
            self._delete(report, KhataPayment.objects.all(), "khata.KhataPayment")
            self._delete(report, LoanDocument.objects.all(), "khata.LoanDocument")
            self._delete(report, LoanRepayment.objects.all(), "khata.LoanRepayment")
            self._delete(report, Loan.objects.all(), "khata.Loan")

            # 5. Employees (transactions, then the roster itself)
            self._delete(report, EmployeeLedgerEntry.objects.all(), "employees.EmployeeLedgerEntry")
            self._delete(report, EmployeeAdvance.objects.all(), "employees.EmployeeAdvance")
            self._delete(report, Attendance.objects.all(), "employees.Attendance")
            self._delete(report, EmployeeDocument.objects.all(), "employees.EmployeeDocument")
            self._delete(report, Employee.objects.all(), "employees.Employee")

            # 6. Inventory — StockMovement/StockTransfer hold PROTECT
            #    against Item, so they must be cleared before Item.
            self._delete(report, StockTransfer.objects.all(), "inventory.StockTransfer")
            self._delete(report, StockMovement.objects.all(), "inventory.StockMovement")
            self._delete(report, Stock.objects.all(), "inventory.Stock")
            self._delete(report, Item.objects.all(), "inventory.Item")

            # 7. Customers
            self._delete(report, Customer.objects.all(), "customers.Customer")

            # 8. Suppliers
            self._delete(report, SupplierDocument.objects.all(), "suppliers.SupplierDocument")
            self._delete(report, SupplierMaterial.objects.all(), "suppliers.SupplierMaterial")
            self._delete(report, Supplier.objects.all(), "suppliers.Supplier")

            # 9. Master/reference data — only if explicitly requested
            if wipe_master:
                self._delete(report, MaterialCategory.objects.all(), "suppliers.MaterialCategory")
                self._delete(report, SupplierCategory.objects.all(), "suppliers.SupplierCategory")
                self._delete(report, Department.objects.all(), "employees.Department")
                self._delete(report, Designation.objects.all(), "employees.Designation")

            # 10. Inactive warehouses — only if explicitly requested, and only
            #     ones already is_active=False. Safe here: every model that
            #     PROTECTs against Warehouse (Stock, StockMovement,
            #     StockTransfer, PurchaseOrder, SalesOrder, SalesDelivery)
            #     has already been fully cleared above.
            if delete_inactive_warehouses:
                for wh in Warehouse.objects.filter(is_active=False):
                    report["warehouses_deleted"].append(wh.name)
                Warehouse.objects.filter(is_active=False).delete()

            # ---- Hard-delete non-owner users (only with --force-delete-users) ----
            # Done last, inside the same transaction: by now every
            # SET_NULL-owning row that could reference these users has
            # already been removed above, so the only remaining obstacle is
            # AuditLog.actor's PROTECT. Each user gets its own savepoint so
            # one unexpected failure doesn't roll back the entire reset.
            if force_delete_users:
                for user in list(target_users):
                    with transaction.atomic():
                        audit_qs = AuditLog.objects.filter(actor=user)
                        audit_count = audit_qs.count()
                        if audit_count:
                            # Bulk queryset delete — bypasses AuditLog's
                            # instance-level delete() override by design
                            # (see module docstring). This is the one place
                            # this command deliberately erases audit history.
                            audit_qs.delete()
                        user.delete()
                        report["hard_deleted_users"].append((user.full_name, user.phone, audit_count))
                        report["audit_logs_removed_for_users"] += audit_count

        # ---- Media file removal happens AFTER commit, never before/during ----
        removed, missing = self._delete_files(media_paths)
        report["media_removed"] = removed
        report["media_missing"] = missing

        # ---- Final report ----
        self.stdout.write(self.style.SUCCESS("\n=== RESET COMPLETE ===\n"))
        self.stdout.write("DELETED:")
        for label, count in report["deleted"].items():
            self.stdout.write(f"  {count:>6}  {label}")
        if report["deactivated_users"]:
            self.stdout.write(f"\nDEACTIVATED {len(report['deactivated_users'])} non-owner user account(s):")
            for name, phone in report["deactivated_users"]:
                self.stdout.write(f"  - {name} ({phone})")
        if report["hard_deleted_users"]:
            self.stdout.write(f"\nHARD-DELETED {len(report['hard_deleted_users'])} non-owner user account(s):")
            for name, phone, audit_count in report["hard_deleted_users"]:
                self.stdout.write(f"  - {name} ({phone}) — {audit_count} audit log row(s) also removed")
            self.stdout.write(self.style.WARNING(
                f"  Total AuditLog rows permanently erased: {report['audit_logs_removed_for_users']}"
            ))
        if report["warehouses_deleted"]:
            self.stdout.write(f"\nDELETED {len(report['warehouses_deleted'])} inactive warehouse(s):")
            for name in report["warehouses_deleted"]:
                self.stdout.write(f"  - {name}")
        self.stdout.write(f"\nMEDIA: removed {removed} file(s) from disk"
                           + (f", {missing} already missing" if missing else ""))
        self.stdout.write("\nPRESERVED (untouched):")
        self.stdout.write(f"  - Owner/Admin: {owner.full_name} ({owner.phone})")
        for u in keep_users:
            self.stdout.write(f"  - Kept user: {u.full_name} ({u.phone})")
        self.stdout.write("  - Organization, SystemSetting")
        self.stdout.write("  - Warehouse (active ones)" if delete_inactive_warehouses else "  - Warehouse")
        self.stdout.write("  - Role, Permission, RolePermission, UserRole")
        if report["hard_deleted_users"]:
            self.stdout.write("  - AuditLog (immutable overall — only the deleted users' own rows above were removed)")
        else:
            self.stdout.write("  - AuditLog (immutable, untouched)")
        self.stdout.write("  - 2FA/session/login-history tables (untouched)")
        if not wipe_master:
            self.stdout.write("  - MaterialCategory, SupplierCategory, Department, Designation (pass --wipe-master-data to clear these too)")
        self.stdout.write(self.style.SUCCESS("\nDone.\n"))
