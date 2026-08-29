from django.conf import settings
from django.db import models

from apps.core.models import OrganizationScopedModel, TimeStampedModel, UUIDModel

# Sensitive-data guard (Problem 4, "DRAFT + SECURITY ACTIONS" / "DRAFT
# STORAGE"): keys anywhere in a draft's `data` payload whose name
# contains any of these substrings (case-insensitive) are stripped
# before saving — see Draft.sanitize_data. Deliberately narrow and
# specific to the categories the requirement doc names explicitly
# (OTP codes, passwords, tokens, secrets, credentials) rather than a
# broad "code" match, which would also catch legitimate business fields
# like item_code/promo_code and silently corrupt real form data.
SENSITIVE_KEY_SUBSTRINGS = (
    "otp",
    "password",
    "token",
    "secret",
    "credential",
)


class Draft(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Pre-handover fix (Problem 4 — "Automatic Draft System").

    A single, generic, module-agnostic autosave slot for any long-running
    ERP form. Rather than a bespoke draft table per module (SalesDraft,
    PurchaseDraft, CustomerDraft, ...), every form just picks a
    `module` + `form_type` string pair (see MODULE_CHOICES below for the
    set the requirement doc names) and this one table serves all of
    them — the frontend's shared useDraftAutosave.js hook is what each
    form actually talks to; forms never need their own backend code for
    this. `data` is an opaque JSON blob from this app's point of view —
    each form defines its own shape and is responsible for restoring it.

    Ownership (Problem 4, "DRAFT OWNERSHIP"): every queryset in
    views.py is filtered to `user=request.user` — Ali's drafts are never
    visible to anyone else, including other users in the same
    organization (organization is still recorded, matching every other
    table's tenancy convention, but is not by itself sufficient scoping
    here — see DraftViewSet.get_queryset).

    Multiple drafts (Problem 4, "MULTIPLE DRAFTS"): no uniqueness
    constraint on (user, module, form_type) — a user may have several
    concurrent "New Sale" drafts open across different tabs/sessions,
    each with its own id, exactly like the doc's "Sales Draft 1 / Sales
    Draft 2" example.

    Lifecycle (Problem 4, "WHEN A DRAFT BECOMES A REAL RECORD"): there is
    deliberately no `status` field — a completed draft is simply
    DELETED by the frontend once the real record (Sale/Purchase/...)
    is successfully created, which already satisfies "the draft must be
    removed" without an extra status/cleanup step. If the real
    submission fails, the frontend simply does not delete the draft, so
    it's still there next time — no special "failed" handling needed
    either.
    """

    MODULE_SALES = "sales"
    MODULE_PURCHASES = "purchases"
    MODULE_CUSTOMERS = "customers"
    MODULE_SUPPLIERS = "suppliers"
    MODULE_INVENTORY = "inventory"
    MODULE_EMPLOYEES = "employees"
    MODULE_KHATA = "khata"
    MODULE_LOANS = "loans"
    MODULE_SETTINGS = "settings"
    MODULE_CHOICES = [
        (MODULE_SALES, "Sales"),
        (MODULE_PURCHASES, "Purchases"),
        (MODULE_CUSTOMERS, "Customers"),
        (MODULE_SUPPLIERS, "Suppliers"),
        (MODULE_INVENTORY, "Inventory"),
        (MODULE_EMPLOYEES, "Employees"),
        (MODULE_KHATA, "Khata"),
        (MODULE_LOANS, "Loans"),
        (MODULE_SETTINGS, "Settings"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="drafts"
    )
    module = models.CharField(max_length=20, choices=MODULE_CHOICES)
    # Free-form (not a choices field) — new form types shouldn't need a
    # migration; e.g. "new_sale", "edit_sale", "new_customer", ... — each
    # module's frontend defines and owns its own form_type strings.
    form_type = models.CharField(max_length=50)
    # Optional — set when this draft is for EDITING an existing record
    # (e.g. "edit_customer" for customer <record_id>), so a form can look
    # up "is there already a draft for the record I'm editing" rather
    # than only ever "is there a draft for this form_type in general".
    # Left as a plain string (not a FK) since it may point at a row in
    # any of several different apps' tables depending on `module`.
    record_id = models.CharField(max_length=64, blank=True, default="")
    title = models.CharField(
        max_length=255,
        help_text="Display title shown in the draft list, e.g. 'Sale — ABC Company'.",
    )
    data = models.JSONField(
        help_text="The form's own saved state. Never contains OTPs, passwords, tokens, "
        "or other secrets — see SENSITIVE_KEY_SUBSTRINGS/sanitize_data."
    )

    class Meta:
        db_table = "drafts"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["user", "module", "form_type", "updated_at"]),
            models.Index(fields=["user", "module", "record_id"]),
        ]

    def __str__(self):
        return f"{self.module}/{self.form_type} draft for {self.user.phone} — {self.title}"

    @staticmethod
    def sanitize_data(data):
        """
        Recursively strips any dict key (at any nesting depth, including
        inside lists of dicts) whose name contains one of
        SENSITIVE_KEY_SUBSTRINGS, case-insensitively. Called from
        serializers.DraftSerializer.validate_data — belt-and-suspenders
        alongside the frontend hook's own filtering (see
        useDraftAutosave.js), since the backend must not trust the
        frontend to have done this correctly.
        """

        def _clean(value):
            if isinstance(value, dict):
                return {
                    key: _clean(val)
                    for key, val in value.items()
                    if not any(bad in key.lower() for bad in SENSITIVE_KEY_SUBSTRINGS)
                }
            if isinstance(value, list):
                return [_clean(item) for item in value]
            return value

        return _clean(data)
