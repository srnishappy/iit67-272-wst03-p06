from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AppError, parse_integrity_error
from app.models import Patient, PatientDisease
from app.schemas import PatientCreate, PatientDeleteOut, PatientOut, PatientUpdate

router = APIRouter(prefix="/api/v1/patients", tags=["Patients (ตารางหลักที่ 1)"])


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)) -> Patient:
    existing = db.scalar(select(Patient).where(Patient.hn == payload.hn))
    if existing is not None:
        raise AppError(
            status_code=409,
            error_layer="business_rule",
            error_code="DUPLICATE_HN",
            detail=f"รหัสผู้ป่วย '{payload.hn}' มีอยู่ในระบบแล้ว (BR-07)",
        )

    patient = Patient(**payload.model_dump())
    db.add(patient)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc
    db.refresh(patient)
    return patient


@router.get("", response_model=list[PatientOut])
def list_patients(
    search: str | None = Query(default=None, description="ค้นหาจาก hn หรือ full_name"),
    db: Session = Depends(get_db),
) -> list[Patient]:
    stmt = select(Patient).order_by(Patient.patient_id.asc())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Patient.hn.ilike(pattern), Patient.full_name.ilike(pattern)))
    return list(db.scalars(stmt).all())


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db)) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="PATIENT_NOT_FOUND",
            detail=f"ไม่พบข้อมูลผู้ป่วยรหัส {patient_id}",
        )
    return patient


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: int, payload: PatientUpdate, db: Session = Depends(get_db)
) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="PATIENT_NOT_FOUND",
            detail=f"ไม่พบข้อมูลผู้ป่วยรหัส {patient_id}",
        )

    # BR-04: Updated DOB must not be later than any existing diagnosis date
    earliest_diag = db.scalar(
        select(func.min(PatientDisease.diagnosed_date)).where(
            PatientDisease.patient_id == patient_id
        )
    )
    if earliest_diag is not None and payload.date_of_birth > earliest_diag:
        raise AppError(
            status_code=400,
            error_layer="business_rule",
            error_code="DOB_AFTER_DIAGNOSIS",
            detail=(
                f"วันเกิดใหม่ ({payload.date_of_birth}) ช้ากว่าวันที่วินิจฉัยเดิม ({earliest_diag}) "
                "ของผู้ป่วยรายนี้ (BR-04)"
            ),
        )

    for field, value in payload.model_dump().items():
        setattr(patient, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc
    db.refresh(patient)
    return patient


@router.delete("/{patient_id}", response_model=PatientDeleteOut)
def delete_patient(patient_id: int, db: Session = Depends(get_db)) -> PatientDeleteOut:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="PATIENT_NOT_FOUND",
            detail=f"ไม่พบข้อมูลผู้ป่วยรหัส {patient_id}",
        )

    # Rely on PostgreSQL FK ON DELETE RESTRICT (BR-03) and translate IntegrityError -> HTTP 409
    db.delete(patient)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc

    return PatientDeleteOut(
        message=f"ลบข้อมูลผู้ป่วยรหัส {patient_id} เรียบร้อยแล้ว",
        deleted_patient_id=patient_id,
    )
