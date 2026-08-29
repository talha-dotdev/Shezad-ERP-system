"""
Shared helpers for resolving the organization's company logo.

Every consumer that needs to show/print the company logo (Settings UI,
Sidebar, Login page, Reports PDF/Excel exporters, Sales invoice, Khata
payment receipts) should go through resolve_logo_url()/resolve_logo_path()
instead of reading `organization.logo` directly and building its own URL —
that was the root cause of the logo not showing up in some places: a
couple of call sites built a *relative* URL (`organization.logo.url`,
e.g. "/media/organization_logos/xyz.png") and handed it straight to the
frontend, which is only ever correct when the frontend happens to be
served from the exact same origin as the Django backend. In dev
(Vite on :5173, Django on :8000) — and in a lot of production setups too
— that relative path 404s because the browser resolves it against the
*frontend's* origin, not the API's. OrganizationSerializer.get_logo_url()
already did this correctly (via request.build_absolute_uri()); these
helpers just make that the one implementation everyone uses.
"""
import os


def resolve_logo_url(organization, request=None):
    """
    Absolute URL suitable for <img src="...">. None if there is no logo
    or the storage backend can't produce a URL for it — every caller must
    already treat a missing logo as "show the fallback", never as an
    error, so returning None here is always safe.
    """
    if not organization or not getattr(organization, "logo", None):
        return None
    try:
        url = organization.logo.url
    except Exception:
        return None
    if request is not None:
        return request.build_absolute_uri(url)
    return url


def resolve_logo_path(organization):
    """
    Local filesystem path to the logo file, for consumers that embed the
    image directly (reportlab/openpyxl) rather than fetch it over HTTP.
    None if there's no logo, or the file isn't reachable on local storage
    (e.g. a non-local storage backend where `.path` isn't supported) —
    callers must treat that exactly like "no logo" and simply omit the
    image, never let it break document generation.
    """
    if not organization or not getattr(organization, "logo", None):
        return None
    try:
        if organization.logo and os.path.isfile(organization.logo.path):
            return organization.logo.path
    except Exception:
        pass
    return None
