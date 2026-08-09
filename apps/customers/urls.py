from rest_framework.routers import DefaultRouter

from .views import CustomerViewSet

app_name = "customers"

router = DefaultRouter()
# Registered at the app root (not r"customers") because the root urlconf
# already mounts this app at "api/v1/customers/" — matches the sibling
# "api/v1/auth/" convention (apps.accounts.urls) instead of doubling the
# segment into ".../customers/customers/".
router.register(r"", CustomerViewSet, basename="customer")

urlpatterns = router.urls
