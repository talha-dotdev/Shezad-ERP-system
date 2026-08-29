"""
Shared "Today / This Week / This Month / ... / Custom Range" resolver
used by every report endpoint (module brief Section 14). One function so
every report interprets the same range_key identically instead of each
view re-deriving its own start/end date math.
"""
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

TODAY = "today"
YESTERDAY = "yesterday"
THIS_WEEK = "this_week"
THIS_MONTH = "this_month"
PREVIOUS_MONTH = "previous_month"
THIS_YEAR = "this_year"
CUSTOM = "custom"

RANGE_CHOICES = [TODAY, YESTERDAY, THIS_WEEK, THIS_MONTH, PREVIOUS_MONTH, THIS_YEAR, CUSTOM]


def resolve_date_range(range_key, date_from=None, date_to=None):
    """
    Returns (date_from, date_to) — both inclusive `date` objects, or
    (None, None) for "all time" when range_key is omitted and no explicit
    dates are given. `range_key` defaults to CUSTOM when explicit dates
    are supplied without a range_key, so a caller can pass just
    date_from/date_to without also specifying "custom" by name.
    """
    today = timezone.localdate()
    range_key = (range_key or (CUSTOM if (date_from or date_to) else THIS_MONTH)).lower()

    if range_key == TODAY:
        return today, today
    if range_key == YESTERDAY:
        y = today - timedelta(days=1)
        return y, y
    if range_key == THIS_WEEK:
        start = today - timedelta(days=today.weekday())
        return start, today
    if range_key == THIS_MONTH:
        return today.replace(day=1), today
    if range_key == PREVIOUS_MONTH:
        first_of_this_month = today.replace(day=1)
        last_of_prev_month = first_of_this_month - timedelta(days=1)
        first_of_prev_month = last_of_prev_month.replace(day=1)
        return first_of_prev_month, last_of_prev_month
    if range_key == THIS_YEAR:
        return today.replace(month=1, day=1), today
    if range_key == CUSTOM:
        if not date_from and not date_to:
            raise ValidationError({"date_range": "custom requires date_from and/or date_to."})
        return date_from, date_to

    raise ValidationError({"date_range": f"Unknown date_range '{range_key}'. Choose one of {RANGE_CHOICES}."})


def range_label(range_key, date_from, date_to):
    if date_from and date_to and date_from == date_to:
        return date_from.isoformat()
    if date_from and date_to:
        return f"{date_from.isoformat()} to {date_to.isoformat()}"
    if date_from:
        return f"From {date_from.isoformat()}"
    if date_to:
        return f"Up to {date_to.isoformat()}"
    return "All time"
