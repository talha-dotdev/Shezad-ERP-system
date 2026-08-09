"""
Phase 7 — Session Management: turns a raw `User-Agent` header into a
"Chrome on Windows"-style label for the Active Sessions / Devices list.

Deliberately hand-rolled with plain string checks rather than adding a
third-party dependency (e.g. `user-agents`) for what SRS Phase 7 only
needs as a friendly label, not a precise device-detection engine — a
handful of substring checks, ordered most-specific-first, covers the
overwhelming majority of real browsers/OSes without a new pip package to
track/update. Falls back to "Unknown device" for anything unrecognized
(scripts, curl, unusual embedded webviews) rather than guessing wrong.
"""

# Order matters: Edge/Opera/Chrome UAs all also contain "Safari" (and
# Edge/Opera also contain "Chrome"), so the more specific tokens must be
# checked first.
_BROWSER_TOKENS = [
    ("Edg/", "Edge"),
    ("EdgA/", "Edge"),
    ("EdgiOS/", "Edge"),
    ("OPR/", "Opera"),
    ("Opera", "Opera"),
    ("SamsungBrowser/", "Samsung Internet"),
    ("Firefox/", "Firefox"),
    ("CriOS/", "Chrome"),
    ("FxiOS/", "Firefox"),
    ("Chrome/", "Chrome"),
    ("Safari/", "Safari"),
    ("MSIE ", "Internet Explorer"),
    ("Trident/", "Internet Explorer"),
]

_OS_TOKENS = [
    ("Windows NT 10.0", "Windows 10/11"),
    ("Windows NT", "Windows"),
    ("iPhone", "iOS"),
    ("iPad", "iPadOS"),
    ("Mac OS X", "macOS"),
    ("Android", "Android"),
    ("CrOS", "ChromeOS"),
    ("Linux", "Linux"),
]


def _match_token(user_agent, tokens):
    for token, label in tokens:
        if token in user_agent:
            return label
    return None


def parse_user_agent(user_agent):
    """Returns (browser, operating_system, display_label) — each a string,
    falling back to "Unknown" pieces and a generic label for anything the
    lightweight matcher above doesn't recognize."""
    user_agent = user_agent or ""
    browser = _match_token(user_agent, _BROWSER_TOKENS) or "Unknown browser"
    operating_system = _match_token(user_agent, _OS_TOKENS) or "Unknown OS"

    if browser == "Unknown browser" and operating_system == "Unknown OS":
        label = "Unknown device"
    else:
        label = f"{browser} on {operating_system}"
    return browser, operating_system, label
