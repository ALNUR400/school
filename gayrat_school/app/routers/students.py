import datetime as dt
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User, Student, Attendance, Result, RoleEnum, AttendanceStatusEnum, Lesson, WeekDayEnum
)
from app.schemas import StudentCreate, StudentUpdate, StudentOut, StudentDashboardOut
from app.security import get_current_user, require_roles, hash_password

router = APIRouter(prefix="/api/students", tags=["O'quvchilar"])


def _attendance_percent(db: Session, student_id: int) -> float:
    total = db.query(Attendance).filter(Attendance.student_id == student_id).count()
    if total == 0:
        return 0.0
    present = (
        db.query(Attendance)
        .filter(Attendance.student_id == student_id, Attendance.status == AttendanceStatusEnum.present)
        .count()
    )
    return round(present / total * 100, 1)


def _average_score(db: Session, student_id: int) -> float:
    results = db.query(Result).filter(Result.student_id == student_id).all()
    if not results:
        return 0.0
    scaled = [(r.score / r.max_score) * 5 for r in results if r.max_score]
    return round(sum(scaled) / len(scaled), 2) if scaled else 0.0


@router.get("/me/dashboard", response_model=StudentDashboardOut)
def my_dashboard(current_user: User = Depends(require_roles(RoleEnum.student)), db: Session = Depends(get_db)):
    """O'quvchining shaxsiy kabineti uchun umumiy ma'lumot (bosh sahifa kartalari)."""
    student = current_user.student_profile
    if not student:
        raise HTTPException(status_code=404, detail="O'quvchi profili topilmadi")

    group = student.group
    course = group.course if group else None
    teacher = group.teacher if group else None

    next_lesson_text = None
    if group:
        today_idx = dt.date.today().weekday()  # 0=Mon
        weekdays_order = list(WeekDayEnum)
        lessons = db.query(Lesson).filter(Lesson.group_id == group.id).all()
        if lessons:
            # eng yaqin darsni topamiz (hafta bo'yicha aylanma)
            best = None
            best_delta = None
            for lesson in lessons:
                l_idx = weekdays_order.index(lesson.weekday)
                delta = (l_idx - today_idx) % 7
                if delta == 0 and lesson.start_time < dt.datetime.now().time():
                    delta = 7
                if best_delta is None or delta < best_delta:
                    best_delta, best = delta, lesson
            if best:
                next_lesson_text = f"{best.weekday.value}, {best.start_time.strftime('%H:%M')}"

    return StudentDashboardOut(
        full_name=student.full_name,
        group_name=group.name if group else None,
        course_name=course.name if course else None,
        teacher_name=teacher.full_name if teacher else None,
        attendance_percent=_attendance_percent(db, student.id),
        average_score=_average_score(db, student.id),
        courses_count=1 if course else 0,
        pending_homeworks=db.query(Result).filter(
            Result.student_id == student.id, Result.type == "homework"
        ).count(),
        next_lesson=next_lesson_text,
        photo_url=student.photo_url,
    )


@router.get("/me/profile", response_model=StudentOut)
def my_profile(current_user: User = Depends(require_roles(RoleEnum.student)), db: Session = Depends(get_db)):
    if not current_user.student_profile:
        raise HTTPException(status_code=404, detail="Profil topilmadi")
    return current_user.student_profile


# ---------------------------------------------------------------------------
# Admin: o'quvchilarni boshqarish
# ---------------------------------------------------------------------------
@router.get("", response_model=List[StudentOut])
def list_students(
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin, RoleEnum.teacher)),
    db: Session = Depends(get_db),
):
    return db.query(Student).all()


@router.post("", response_model=StudentOut, status_code=201)
def create_student(
    data: StudentCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.login == data.login).first():
        raise HTTPException(status_code=400, detail="Bu login band")

    user = User(
        login=data.login,
        phone=data.phone,
        hashed_password=hash_password(data.password),
        role=RoleEnum.student,
    )
    db.add(user)
    db.flush()  # user.id ni olish uchun

    student = Student(
        user_id=user.id,
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        birth_date=data.birth_date,
        gender=data.gender,
        photo_url=data.photo_url,
        group_id=data.group_id,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@router.put("/{student_id}", response_model=StudentOut)
def update_student(
    student_id: int,
    data: StudentUpdate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="O'quvchi topilmadi")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(student, field, value)
    db.commit()
    db.refresh(student)
    return student


@router.delete("/{student_id}", status_code=204)
def delete_student(
    student_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="O'quvchi topilmadi")
    db.query(User).filter(User.id == student.user_id).delete()
    db.delete(student)
    db.commit()
    return None
