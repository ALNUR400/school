from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Lesson, User, RoleEnum
from app.schemas import LessonCreate, LessonOut
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/api/schedule", tags=["Dars jadvali"])


@router.get("/group/{group_id}", response_model=List[LessonOut])
def group_schedule(group_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Lesson).filter(Lesson.group_id == group_id).all()


@router.get("/me", response_model=List[LessonOut])
def my_schedule(current_user: User = Depends(require_roles(RoleEnum.student)), db: Session = Depends(get_db)):
    student = current_user.student_profile
    if not student or not student.group_id:
        return []
    return db.query(Lesson).filter(Lesson.group_id == student.group_id).all()


@router.post("", response_model=LessonOut, status_code=201)
def create_lesson(
    data: LessonCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    lesson = Lesson(**data.model_dump())
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


@router.delete("/{lesson_id}", status_code=204)
def delete_lesson(
    lesson_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Dars topilmadi")
    db.delete(lesson)
    db.commit()
    return None
