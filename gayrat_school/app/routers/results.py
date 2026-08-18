from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Result, User, RoleEnum
from app.schemas import ResultCreate, ResultOut
from app.security import require_roles

router = APIRouter(prefix="/api/results", tags=["Natijalar"])


@router.get("/me", response_model=List[ResultOut])
def my_results(current_user: User = Depends(require_roles(RoleEnum.student)), db: Session = Depends(get_db)):
    student = current_user.student_profile
    if not student:
        raise HTTPException(status_code=404, detail="Profil topilmadi")
    return db.query(Result).filter(Result.student_id == student.id).order_by(Result.date.desc()).all()


@router.get("/student/{student_id}", response_model=List[ResultOut])
def student_results(
    student_id: int,
    current_user: User = Depends(require_roles(RoleEnum.teacher, RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    return db.query(Result).filter(Result.student_id == student_id).order_by(Result.date.desc()).all()


@router.post("", response_model=ResultOut, status_code=201)
def add_result(
    data: ResultCreate,
    current_user: User = Depends(require_roles(RoleEnum.teacher, RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    payload = data.model_dump()
    if not payload.get("date"):
        import datetime as dt
        payload["date"] = dt.date.today()
    result = Result(**payload, created_by_id=current_user.id)
    db.add(result)
    db.commit()
    db.refresh(result)
    return result
