from django.apps import AppConfig


class DraftsConfig(AppConfig):
    """
    Config for the `drafts` app.

    Pre-handover fix (Problem 4 — "Automatic Draft System"). A single,
    generic, module-agnostic Draft model + API used by every long/multi-
    step form across the ERP (Sales, Purchases, Customers, Suppliers,
    Inventory, Employees, Khata, Loans, Settings, ...) — rather than
    building a bespoke draft mechanism per module, every form just picks
    a `module` + `form_type` string pair and calls the same
    /api/v1/drafts/ endpoints via the shared
    frontend/src/hooks/useDraftAutosave.js hook. See models.py for the
    full design rationale.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.drafts"
    label = "drafts"
    verbose_name = "Drafts"
