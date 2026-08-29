from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.drafts.views import DraftViewSet

router = DefaultRouter()
router.register(r"", DraftViewSet, basename="draft")

urlpatterns = [
    path("", include(router.urls)),
]
