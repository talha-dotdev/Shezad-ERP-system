from rest_framework.views import exception_handler as drf_default_exception_handler


def custom_exception_handler(exc, context):
    """
    Phase 1 / Batch 1.

    Wraps DRF's default exception handler so every error response —
    validation errors, 401s, 403s, 404s, throttling 429s — comes back in
    one consistent shape instead of DRF's default ad hoc formats (a bare
    {"detail": "..."} for some exceptions, a field-keyed dict for
    validation errors, a bare list for others). A consistent shape means
    the React frontend can handle all API errors with one piece of code.

    Response shape:
        {
            "success": false,
            "error": {
                "code": "authentication_failed",   # DRF's exception code
                "message": "Human-readable summary.",
                "details": { ... } | null           # field-level errors, if any
            }
        }

    Non-DRF exceptions (anything drf_default_exception_handler returns
    None for — e.g. an unhandled Python exception) are deliberately left
    untouched here so Django's normal 500 error handling still applies;
    turning every exception into a clean 4xx would hide real bugs.
    """

    response = drf_default_exception_handler(exc, context)

    if response is None:
        return None

    error_code = getattr(exc, "default_code", exc.__class__.__name__.lower())
    message = "An error occurred."
    details = None

    if isinstance(response.data, dict):
        if set(response.data.keys()) == {"detail"}:
            # Single-message exceptions: AuthenticationFailed, NotFound,
            # PermissionDenied, Throttled, etc.
            message = str(response.data["detail"])
            # A few exceptions (e.g. accounts.permissions.
            # OwnerVerificationRequired) attach machine-readable context
            # the frontend needs beyond the human-readable message —
            # surfaced here under the same `details` key normally used
            # for field-validation errors, since it's the same "extra
            # structured info" slot in the response envelope.
            extra_details = getattr(exc, "extra_details", None)
            if extra_details is not None:
                details = extra_details
        else:
            # Field-level validation errors from a Serializer.
            message = "One or more fields failed validation."
            details = response.data
    elif isinstance(response.data, list):
        message = " ".join(str(item) for item in response.data)

    response.data = {
        "success": False,
        "error": {
            "code": error_code,
            "message": message,
            "details": details,
        },
    }
    return response
