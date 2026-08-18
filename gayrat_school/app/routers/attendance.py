from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Attendance, User, RoleEnum, Student
from app.schemas import AttendanceMark, AttendanceOut
from app.security import require_roles

router = APIRouter(prefix="/api/attendance", tags=["Davomat"])


@router.get("/me", response_model=List[AttendanceOut])
def my_attendance(current_user: User = Depends(require_roles(RoleEnum.student)), db: Session = Depends(get_db)):
    student = current_user.student_profile
    if not student:
        raise HTTPException(status_code=404, detail="Profil topilmadi")
    return (
        db.query(Attendance)
        .filter(Attendance.student_id == student.id)
        .order_by(Attendance.date.desc())
        .all()
    )


@router.get("/group/{group_id}", response_model=List[AttendanceOut])
def group_attendance(
    group_id: int,
    current_user: User = Depends(require_roles(RoleEnum.teacher, RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    student_ids = [s.id for s in db.query(Student).filter(Student.group_id == group_id).all()]
    return db.query(Attendance).filter(Attendance.student_id.in_(student_ids)).all()


@router.post("/mark", response_model=AttendanceOut, status_code=201)
def mark_attendance(
    data: AttendanceMark,
    current_user: User = Depends(require_roles(RoleEnum.teacher, RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    """O'qituvchi yoki admin davomatni belgilaydi (bir kunda bitta yozuv, mavjud bo'lsa yangilanadi)."""
    existing = (
        db.query(Attendance)
        .filter(
            Attendance.student_id == data.student_id,
            Attendance.lesson_id == data.lesson_id,
            Attendance.date == data.date,
        )
        .first()
    )
    if existing:
        existing.status = data.status
        existing.marked_by_id = current_user.id
        db.commit()
        db.refresh(existing)
        return existing

    record = Attendance(
        student_id=data.student_id,
        lesson_id=data.lesson_id,
        date=data.date,
        status=data.status,
        marked_by_id=current_user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
