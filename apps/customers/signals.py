# Signal handlers for the `customers` app.
#
# No customer-specific signals are required yet — audit log entries for
# create/update/archive/restore are written explicitly in the view layer
# (apps/customers/views.py) instead of via signals, because writing a
# meaningful AuditLog row needs the acting user (request.user) and a
# before/after snapshot, neither of which a model signal has convenient
# access to. This file exists so a future cross-cutting concern (e.g.
# recalculating a dashboard aggregate when a customer's credit_limit
# changes) has a designated home without a new apps.py wiring change.
