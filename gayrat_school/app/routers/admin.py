import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Student, Teacher, Course, Group, Lesson, Attendance, AttendanceStatusEnum,
    User, RoleEnum, WeekDayEnum,
)
from app.schemas import AdminDashboardOut
from app.security import require_roles

router = APIRouter(prefix="/api/admin", tags=["Admin Dashboard"])

_WEEKDAY_MAP = {
    0: WeekDayEnum.mon, 1: WeekDayEnum.tue, 2: WeekDayEnum.wed,
    3: WeekDayEnum.thu, 4: WeekDayEnum.fri, 5: WeekDayEnum.sat, 6: WeekDayEnum.sun,
}


@router.get("/dashboard", response_model=AdminDashboardOut)
def dashboard(
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    total_students = db.query(Student).filter(Student.is_active == True).count()  # noqa: E712
    total_teachers = db.query(Teacher).count()
    total_courses = db.query(Course).filter(Course.is_active == True).count()  # noqa: E712
    total_groups = db.query(Group).filter(Group.is_active == True).count()  # noqa: E712

    today_weekday = _WEEKDAY_MAP[dt.date.today().weekday()]
    todays_lessons = db.query(Lesson).filter(Lesson.weekday == today_weekday).count()

    total_att = db.query(Attendance).count()
    if total_att:
        present = db.query(Attendance).filter(Attendance.status == AttendanceStatusEnum.present).count()
        avg_attendance = round(present / total_att * 100, 1)
    else:
        avg_attendance = 0.0

    return AdminDashboardOut(
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        total_groups=total_groups,
        todays_lessons=todays_lessons,
        average_attendance=avg_attendance,
    )
