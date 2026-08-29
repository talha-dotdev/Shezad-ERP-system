from rest_framework.routers import DefaultRouter

from .views import (
    AttendanceViewSet,
    DepartmentViewSet,
    DesignationViewSet,
    EmployeeAdvanceViewSet,
    EmployeeDocumentViewSet,
    EmployeeLedgerEntryViewSet,
    EmployeeViewSet,
)

app_name = "employees"

router = DefaultRouter()
router.register(r"departments", DepartmentViewSet, basename="department")
router.register(r"designations", DesignationViewSet, basename="designation")
router.register(r"employees", EmployeeViewSet, basename="employee")
router.register(r"employee-documents", EmployeeDocumentViewSet, basename="employeedocument")
router.register(r"attendance", AttendanceViewSet, basename="attendance")
router.register(r"advances", EmployeeAdvanceViewSet, basename="employeeadvance")
router.register(r"ledger-entries", EmployeeLedgerEntryViewSet, basename="employeeledgerentry")

urlpatterns = router.urls
