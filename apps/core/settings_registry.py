"""
Central registry and resolver for org-configurable Settings values backed
by apps.core.models.SystemSetting (Database Architecture, Section 9.8).

Naming convention (Settings module, Phase 1): "<module>.<setting_name>",
all lowercase, dot-separated, matching the module names used elsewhere in
the ERP (sales, purchases, khata, inventory, employees, documents). Every
key an app actually reads must be registered here first — this file is the
single source of truth for what settings exist, their defaults, and their
display metadata, so the Settings UI can render human-readable controls
instead of exposing raw SystemSetting JSON editing.

Do NOT read/write SystemSetting rows directly from other apps — always go
through get_setting_value() / get_settings_bulk() / set_setting_value()
here, so every consumer agrees on defaults, key names, and typing.
"""
from decimal import Decimal, InvalidOperation

from apps.core.models import SystemSetting

SETTING_TYPE_STRING = "string"
SETTING_TYPE_DECIMAL = "decimal"
SETTING_TYPE_CHOICE = "choice"
SETTING_TYPE_BOOLEAN = "boolean"
SETTING_TYPE_INTEGER = "integer"
SETTING_TYPE_TIME = "time"

# ---------------------------------------------------------------------------
# Registry
#
# Every default value below matches the literal that was previously
# hardcoded at each setting's original call site (see the Settings module
# inspection report) — changing a setting changes only *new* records; nothing
# here alters existing data or sequence numbers.
# ---------------------------------------------------------------------------
SETTINGS_REGISTRY = {
    # --- Sales -------------------------------------------------------
    "sales.numbering_prefix": {
        "default": "SAL",
        "label": "Sales Order Number Prefix",
        "help_text": "New sales orders are numbered <PREFIX>-<YEAR>-0001. Existing numbers never change.",
        "category": "sales",
        "type": SETTING_TYPE_STRING,
    },
    "sales.delivery_numbering_prefix": {
        "default": "DEL",
        "label": "Delivery Number Prefix",
        "help_text": "New sales deliveries are numbered <PREFIX>-<YEAR>-0001.",
        "category": "sales",
        "type": SETTING_TYPE_STRING,
    },
    "sales.return_numbering_prefix": {
        "default": "SR",
        "label": "Sales Return Number Prefix",
        "help_text": "New sales returns are numbered <PREFIX>-<YEAR>-0001.",
        "category": "sales",
        "type": SETTING_TYPE_STRING,
    },
    "sales.default_payment_method": {
        "default": "cash",
        "label": "Default Sales Payment Method",
        "help_text": "Pre-selected payment method when recording a new sales payment.",
        "category": "financial",
        "type": SETTING_TYPE_CHOICE,
        "choices": ["cash", "bank_transfer", "cheque", "card", "other"],
    },

    # --- Purchases ----------------------------------------------------
    "purchases.numbering_prefix": {
        "default": "PUR",
        "label": "Purchase Order Number Prefix",
        "help_text": "New purchase orders are numbered <PREFIX>-<YEAR>-0001. Existing numbers never change.",
        "category": "purchases",
        "type": SETTING_TYPE_STRING,
    },
    "purchases.receipt_numbering_prefix": {
        "default": "GR",
        "label": "Goods Receipt Number Prefix",
        "help_text": "New goods receipts are numbered <PREFIX>-<YEAR>-0001.",
        "category": "purchases",
        "type": SETTING_TYPE_STRING,
    },
    "purchases.return_numbering_prefix": {
        "default": "PRET",
        "label": "Purchase Return Number Prefix",
        "help_text": "New purchase returns are numbered <PREFIX>-<YEAR>-0001.",
        "category": "purchases",
        "type": SETTING_TYPE_STRING,
    },
    "purchases.default_payment_method": {
        "default": "cash",
        "label": "Default Purchase Payment Method",
        "help_text": "Pre-selected payment method when recording a new supplier payment.",
        "category": "financial",
        "type": SETTING_TYPE_CHOICE,
        "choices": ["cash", "bank_transfer", "check", "card", "other"],
    },

    # --- Khata ----------------------------------------------------------
    "khata.payment_numbering_prefix": {
        "default": "PAY",
        "label": "Khata Payment Number Prefix",
        "help_text": "New Khata payments are numbered <PREFIX>-<YEAR>-0001.",
        "category": "khata",
        "type": SETTING_TYPE_STRING,
    },
    "khata.adjustment_numbering_prefix": {
        "default": "ADJ",
        "label": "Khata Adjustment Number Prefix",
        "help_text": "New Khata adjustments are numbered <PREFIX>-<YEAR>-0001.",
        "category": "khata",
        "type": SETTING_TYPE_STRING,
    },
    "khata.loan_numbering_prefix": {
        "default": "LN",
        "label": "Loan Number Prefix",
        "help_text": "New loans are numbered <PREFIX>-<YEAR>-0001.",
        "category": "khata",
        "type": SETTING_TYPE_STRING,
    },

    # --- Inventory -----------------------------------------------------
    "inventory.default_reorder_level": {
        "default": None,
        "label": "Default Reorder Level (new items only)",
        "help_text": "Pre-fills the reorder level when adding a new item. Existing items are never changed.",
        "category": "inventory",
        "type": SETTING_TYPE_DECIMAL,
    },

    # --- Employees -------------------------------------------------------
    "employees.default_payment_frequency": {
        "default": "daily",
        "label": "Default Payment Frequency",
        "help_text": "Pre-selected payment frequency when adding a new employee.",
        "category": "employees",
        "type": SETTING_TYPE_CHOICE,
        "choices": ["daily", "weekly", "monthly"],
    },

    # --- Documents / printing --------------------------------------------
    "documents.footer_text": {
        "default": "Made by Talha",
        "label": "Document Footer Text",
        "help_text": "Shown at the bottom of every PDF/Excel report export, and on printed receipts/statements.",
        "category": "documents",
        "type": SETTING_TYPE_STRING,
    },

    # --- Backup & Recovery ----------------------------------------------
    # Policy only -- the history of actual backup attempts lives in
    # apps.core.models.BackupRecord, not here. Read/written exclusively
    # through apps.core.backup_views.BackupSettingsView (which layers its
    # own validation -- e.g. day_of_week only required when frequency is
    # "weekly" -- on top of the per-key validation these entries already
    # give every other setting for free). Also listed in this shared
    # registry (rather than a private dict) so SettingsSummaryView and any
    # future consumer can resolve/display them exactly like every other
    # module's settings, with one source of truth for defaults.
    "backup.enabled": {
        "default": False,
        "label": "Automatic Backups Enabled",
        "help_text": "Turns the scheduled backup job on or off for this organization.",
        "category": "backup",
        "type": SETTING_TYPE_BOOLEAN,
    },
    "backup.frequency": {
        "default": "daily",
        "label": "Backup Frequency",
        "help_text": "How often automatic backups run.",
        "category": "backup",
        "type": SETTING_TYPE_CHOICE,
        "choices": ["daily", "weekly"],
    },
    "backup.time": {
        "default": "02:00",
        "label": "Backup Time",
        "help_text": "24-hour HH:MM, in the organization's timezone, when the automatic backup runs.",
        "category": "backup",
        "type": SETTING_TYPE_TIME,
    },
    "backup.day_of_week": {
        "default": "sunday",
        "label": "Weekly Backup Day",
        "help_text": "Which day automatic backups run on, when Frequency is Weekly.",
        "category": "backup",
        "type": SETTING_TYPE_CHOICE,
        "choices": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
    },
    "backup.retention_days": {
        "default": 30,
        "label": "Backup Retention",
        "help_text": "Backup files older than this are automatically deleted. Never affects live ERP data.",
        "category": "backup",
        "type": SETTING_TYPE_INTEGER,
        "choices": [7, 14, 30, 60, 90],
    },
}


def _coerce(raw_value, setting_type):
    if raw_value in (None, ""):
        return None
    if setting_type == SETTING_TYPE_DECIMAL:
        try:
            return Decimal(str(raw_value))
        except (InvalidOperation, ValueError):
            return None
    return raw_value


def get_setting_value(organization, key, *, default=...):
    """
    Resolve a single setting's effective value for `organization`: the
    stored SystemSetting row's value if one exists, else the registry
    default (or the `default=` override, if supplied). Returns the
    fallback unconditionally when `organization` is falsy — a safety net
    for any call site that hasn't resolved an organization yet, so a
    numbering generator never raises instead of falling back to the
    previous hardcoded literal.
    """
    meta = SETTINGS_REGISTRY.get(key, {})
    fallback = meta.get("default") if default is ... else default

    if not organization:
        return fallback

    # organization_id= accepts either an Organization instance or a raw
    # pk/UUID, so callers that only have organization_id in scope (e.g.
    # apps.sales/purchases/khata's numbering generators, which historically
    # only take organization_id) don't need to fetch the full row first.
    stored = (
        SystemSetting.objects.filter(organization_id=organization, key=key)
        .values_list("value", flat=True)
        .first()
    )
    if stored in (None, ""):
        return fallback
    return stored


def get_settings_bulk(organization, keys=None):
    """Returns {key: resolved_value} for every registered key (or a subset)."""
    keys = list(keys) if keys else list(SETTINGS_REGISTRY.keys())
    if not organization:
        return {key: SETTINGS_REGISTRY.get(key, {}).get("default") for key in keys}

    stored = {
        row["key"]: row["value"]
        for row in SystemSetting.objects.filter(organization_id=organization, key__in=keys).values("key", "value")
    }
    return {
        key: stored.get(key) if stored.get(key) not in (None, "") else SETTINGS_REGISTRY.get(key, {}).get("default")
        for key in keys
    }


def set_setting_value(organization, key, value):
    """
    Create/update the SystemSetting row for `key`, org-scoped. Raises
    KeyError if `key` isn't registered — callers must only ever write
    known keys (see this module's docstring), never arbitrary
    client-supplied key names.
    """
    if key not in SETTINGS_REGISTRY:
        raise KeyError(f"Unknown setting key: {key!r}")

    meta = SETTINGS_REGISTRY[key]
    value = _coerce(value, meta.get("type"))
    # Bugfix (found while wiring up Backup & Recovery, applies to every
    # existing caller too — e.g. SettingsSummaryView.patch() hits the same
    # path): `organization` is documented/used elsewhere in this module as
    # either an Organization instance or a raw pk. That's fine for the
    # `.filter(organization_id=organization)` reads in get_setting_value/
    # get_settings_bulk above — Django's queryset lookups accept either.
    # update_or_create()'s *create* path does not: passing a model
    # instance straight into the "..._id" kwarg skips the FK descriptor
    # that would normally extract .pk, so Django tries to save the
    # Organization instance itself into a UUID column and raises
    # ValidationError. Normalizing to a raw pk here fixes both forms.
    organization_id = getattr(organization, "pk", organization)
    setting, _created = SystemSetting.objects.update_or_create(
        organization_id=organization_id, key=key, defaults={"value": value}
    )
    return setting
