from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Teacher, Group, Student, User, RoleEnum
from app.schemas import TeacherOut, GroupOut, StudentOut, TeacherCreate
from app.security import require_roles, hash_password

router = APIRouter(prefix="/api/teacher", tags=["O'qituvchi paneli"])


@router.get("/me/groups", response_model=List[GroupOut])
def my_groups(current_user: User = Depends(require_roles(RoleEnum.teacher)), db: Session = Depends(get_db)):
    teacher = current_user.teacher_profile
    if not teacher:
        raise HTTPException(status_code=404, detail="O'qituvchi profili topilmadi")
    return db.query(Group).filter(Group.teacher_id == teacher.id).all()


@router.get("/me/students", response_model=List[StudentOut])
def my_students(current_user: User = Depends(require_roles(RoleEnum.teacher)), db: Session = Depends(get_db)):
    teacher = current_user.teacher_profile
    if not teacher:
        raise HTTPException(status_code=404, detail="O'qituvchi profili topilmadi")
    group_ids = [g.id for g in teacher.groups]
    return db.query(Student).filter(Student.group_id.in_(group_ids)).all()


@router.get("/{teacher_id}", response_model=TeacherOut)
def get_teacher(teacher_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_roles(
    RoleEnum.student, RoleEnum.teacher, RoleEnum.admin, RoleEnum.super_admin
))):
    """O'quvchi o'z o'qituvchisi haqida ma'lumot ko'rishi uchun."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="O'qituvchi topilmadi")
    return teacher


# ---------------------------------------------------------------------------
# Admin: o'qituvchilarni boshqarish
# ---------------------------------------------------------------------------
@router.get("", response_model=List[TeacherOut])
def list_teachers(
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    return db.query(Teacher).all()


@router.post("", response_model=TeacherOut, status_code=201)
def create_teacher(
    data: TeacherCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.login == data.login).first():
        raise HTTPException(status_code=400, detail="Bu login band")

    user = User(
        login=data.login,
        phone=data.phone,
        hashed_password=hash_password(data.password),
        role=RoleEnum.teacher,
    )
    db.add(user)
    db.flush()

    teacher = Teacher(
        user_id=user.id,
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        photo_url=data.photo_url,
        bio=data.bio,
        specialty=data.specialty,
    )
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.delete("/{teacher_id}", status_code=204)
def delete_teacher(
    teacher_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="O'qituvchi topilmadi")
    db.query(User).filter(User.id == teacher.user_id).delete()
    db.delete(teacher)
    db.commit()
    return None
