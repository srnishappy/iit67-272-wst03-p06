from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AppError, parse_integrity_error
from app.models import Disease
from app.schemas import DiseaseCategory, DiseaseCreate, DiseaseDeleteOut, DiseaseOut, DiseaseUpdate

router = APIRouter(prefix="/api/v1/diseases", tags=["Diseases (ตารางหลักที่ 2)"])


@router.post("", response_model=DiseaseOut, status_code=status.HTTP_201_CREATED)
def create_disease(payload: DiseaseCreate, db: Session = Depends(get_db)) -> Disease:
    existing = db.scalar(select(Disease).where(Disease.disease_code == payload.disease_code))
    if existing is not None:
        raise AppError(
            status_code=409,
            error_layer="business_rule",
            error_code="DUPLICATE_DISEASE_CODE",
            detail=f"รหัสโรค '{payload.disease_code}' มีอยู่ในระบบแล้ว (BR-07)",
        )

    disease = Disease(**payload.model_dump())
    db.add(disease)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc
    db.refresh(disease)
    return disease


@router.get("", response_model=list[DiseaseOut])
def list_diseases(
    category: DiseaseCategory | None = Query(default=None, description="กรองตามกลุ่มโรค"),
    is_chronic: bool | None = Query(default=None, description="กรองเฉพาะโรคเรื้อรังหรือไม่"),
    db: Session = Depends(get_db),
) -> list[Disease]:
    stmt = select(Disease).order_by(Disease.disease_id.asc())
    if category is not None:
        stmt = stmt.where(Disease.category == category)
    if is_chronic is not None:
        stmt = stmt.where(Disease.is_chronic == is_chronic)
    return list(db.scalars(stmt).all())


@router.get("/{disease_id}", response_model=DiseaseOut)
def get_disease(disease_id: int, db: Session = Depends(get_db)) -> Disease:
    disease = db.get(Disease, disease_id)
    if disease is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="DISEASE_NOT_FOUND",
            detail=f"ไม่พบข้อมูลโรครหัส {disease_id}",
        )
    return disease


@router.put("/{disease_id}", response_model=DiseaseOut)
def update_disease(
    disease_id: int, payload: DiseaseUpdate, db: Session = Depends(get_db)
) -> Disease:
    disease = db.get(Disease, disease_id)
    if disease is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="DISEASE_NOT_FOUND",
            detail=f"ไม่พบข้อมูลโรครหัส {disease_id}",
        )

    for field, value in payload.model_dump().items():
        setattr(disease, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc
    db.refresh(disease)
    return disease


@router.delete("/{disease_id}", response_model=DiseaseDeleteOut)
def delete_disease(disease_id: int, db: Session = Depends(get_db)) -> DiseaseDeleteOut:
    disease = db.get(Disease, disease_id)
    if disease is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="DISEASE_NOT_FOUND",
            detail=f"ไม่พบข้อมูลโรครหัส {disease_id}",
        )

    # Rely on PostgreSQL FK ON DELETE RESTRICT (BR-03) and translate IntegrityError -> HTTP 409
    db.delete(disease)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc

    return DiseaseDeleteOut(
        message=f"ลบข้อมูลโรครหัส {disease_id} เรียบร้อยแล้ว",
        deleted_disease_id=disease_id,
    )
