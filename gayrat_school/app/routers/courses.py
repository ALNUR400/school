from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Course, Group, User, RoleEnum
from app.schemas import CourseCreate, CourseOut, GroupCreate, GroupOut
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/courses", tags=["Kurslar"])


@router.get("", response_model=List[CourseOut])
def list_courses(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Course).filter(Course.is_active == True).all()  # noqa: E712


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi")
    return course


@router.post("", response_model=CourseOut, status_code=201)
def create_course(
    data: CourseCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    course = Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.put("/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    data: CourseCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi")
    for field, value in data.model_dump().items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/{course_id}", status_code=204)
def delete_course(
    course_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi")
    course.is_active = False  # soft delete
    db.commit()
    return None


# ---------------------------------------------------------------------------
# Guruhlar
# ---------------------------------------------------------------------------
groups_router = APIRouter(prefix="/api/groups", tags=["Guruhlar"])


@groups_router.get("", response_model=List[GroupOut])
def list_groups(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Group).all()


@groups_router.post("", response_model=GroupOut, status_code=201)
def create_group(
    data: GroupCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    group = Group(**data.model_dump())
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


@groups_router.put("/{group_id}", response_model=GroupOut)
def update_group(
    group_id: int,
    data: GroupCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Guruh topilmadi")
    for field, value in data.model_dump().items():
        setattr(group, field, value)
    db.commit()
    db.refresh(group)
    return group


@groups_router.delete("/{group_id}", status_code=204)
def delete_group(
    group_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Guruh topilmadi")
    group.is_active = False
    db.commit()
    return None
