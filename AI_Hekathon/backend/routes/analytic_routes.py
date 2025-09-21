from fastapi import APIRouter
from tools.student_tool import (
    get_total_students_plain,
    get_students_by_department_plain,
    get_recent_onboarded_students_plain,
    get_active_students_last_7_days_plain,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/total")
def total_students():
    result = get_total_students_plain()
    print(f"total students are: {result['Data'].get('total_students', 'N/A')}")
    return result

@router.get("/by-department")
def students_by_department():
    result = get_students_by_department_plain()
    print(f"students by department: {result['Data']}")
    return result

@router.get("/recent")
def recent_onboarded_students(limit: int = 5):
    result = get_recent_onboarded_students_plain(limit)
    print(f"recent onboarded students (limit {limit}): {result['Data']}")
    return result

@router.get("/active")
def active_students():
    result = get_active_students_last_7_days_plain()
    print(f"active students in last 7 days: {result['Data']}")
    return result