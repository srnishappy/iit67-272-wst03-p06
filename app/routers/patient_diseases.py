from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.errors import AppError, parse_integrity_error
from app.models import Disease, Patient, PatientDisease
from app.schemas import (
    DiagnosisStatusType,
    PatientDiseaseCreate,
    PatientDiseaseOut,
    PatientDiseaseUpdate,
)

router = APIRouter(
    prefix="/api/v1/patient-diseases",
    tags=["Patient_Diseases (ตารางเชื่อม M:N)"],
)


def _get_joined_record(db: Session, record_id: int) -> PatientDisease | None:
    stmt = (
        select(PatientDisease)
        .options(joinedload(PatientDisease.patient), joinedload(PatientDisease.disease))
        .where(PatientDisease.record_id == record_id)
    )
    return db.scalar(stmt)


@router.post("", response_model=PatientDiseaseOut, status_code=status.HTTP_201_CREATED)
def create_patient_disease(
    payload: PatientDiseaseCreate, db: Session = Depends(get_db)
) -> PatientDiseaseOut:
    # 1. Verify parent entities exist (Business Rule Layer -> HTTP 404)
    patient = db.get(Patient, payload.patient_id)
    if patient is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="PATIENT_NOT_FOUND",
            detail=f"ไม่พบผู้ป่วยรหัส {payload.patient_id} ไม่สามารถบันทึกประวัติโรคได้",
        )

    disease = db.get(Disease, payload.disease_id)
    if disease is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="DISEASE_NOT_FOUND",
            detail=f"ไม่พบโรครหัส {payload.disease_id} ไม่สามารถบันทึกประวัติโรคได้",
        )

    # 2. BR-04: Cross-table chronological check (diagnosed_date >= patient.date_of_birth)
    if payload.diagnosed_date < patient.date_of_birth:
        raise AppError(
            status_code=400,
            error_layer="business_rule",
            error_code="DIAGNOSED_BEFORE_BIRTH",
            detail=(
                f"วันที่วินิจฉัย ({payload.diagnosed_date}) ต้องไม่เกิดก่อนวันเกิดของผู้ป่วย "
                f"({patient.date_of_birth}) (BR-04)"
            ),
        )

    # 3. BR-06: recovered_date must be >= diagnosed_date
    if payload.recovered_date is not None and payload.recovered_date < payload.diagnosed_date:
        raise AppError(
            status_code=400,
            error_layer="business_rule",
            error_code="INVALID_RECOVERY_DATE",
            detail=(
                f"วันที่รักษาหาย ({payload.recovered_date}) ต้องไม่เกิดก่อนวันที่วินิจฉัย "
                f"({payload.diagnosed_date}) (BR-06)"
            ),
        )

    # 4. BR-01: Prevent same-day duplicate diagnosis for the same patient & disease
    same_day = db.scalar(
        select(PatientDisease).where(
            PatientDisease.patient_id == payload.patient_id,
            PatientDisease.disease_id == payload.disease_id,
            PatientDisease.diagnosed_date == payload.diagnosed_date,
        )
    )
    if same_day is not None:
        raise AppError(
            status_code=409,
            error_layer="business_rule",
            error_code="DUPLICATE_DIAGNOSIS_SAME_DAY",
            detail=(
                f"ผู้ป่วยรหัส {payload.patient_id} มีบันทึกโรค {disease.disease_code} "
                f"ในวันที่ {payload.diagnosed_date} แล้ว (BR-01)"
            ),
        )

    # 5. BR-02: Prevent concurrent 'active' diagnosis for the same patient & disease
    if payload.status == "active":
        active_dup = db.scalar(
            select(PatientDisease).where(
                PatientDisease.patient_id == payload.patient_id,
                PatientDisease.disease_id == payload.disease_id,
                PatientDisease.status == "active",
            )
        )
        if active_dup is not None:
            raise AppError(
                status_code=409,
                error_layer="business_rule",
                error_code="ACTIVE_DIAGNOSIS_EXISTS",
                detail=(
                    f"ผู้ป่วยรหัส {payload.patient_id} ยังมีประวัติโรค {disease.disease_code} "
                    f"ในสถานะ active อยู่แล้ว (record_id={active_dup.record_id}) "
                    "กรุณาปิดเคสเดิมก่อนบันทึกใหม่ (BR-02)"
                ),
            )

    # 6. Insert inside transaction with DB constraint safety net
    record = PatientDisease(**payload.model_dump())
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc

    joined = _get_joined_record(db, record.record_id)
    assert joined is not None
    return PatientDiseaseOut.from_orm_joined(joined)


@router.get("", response_model=list[PatientDiseaseOut])
def list_patient_diseases(
    patient_id: int | None = Query(default=None, gt=0, description="กรองตามรหัสผู้ป่วย"),
    disease_id: int | None = Query(default=None, gt=0, description="กรองตามรหัสโรค"),
    status_filter: DiagnosisStatusType | None = Query(
        default=None, alias="status", description="กรองตามสถานะการรักษา"
    ),
    include_cancelled: bool = Query(
        default=False, description="แสดงรายการที่ถูกยกเลิก (cancelled) ด้วยหรือไม่"
    ),
    db: Session = Depends(get_db),
) -> list[PatientDiseaseOut]:
    stmt = (
        select(PatientDisease)
        .options(joinedload(PatientDisease.patient), joinedload(PatientDisease.disease))
        .order_by(PatientDisease.record_id.asc())
    )
    if patient_id is not None:
        stmt = stmt.where(PatientDisease.patient_id == patient_id)
    if disease_id is not None:
        stmt = stmt.where(PatientDisease.disease_id == disease_id)

    if status_filter is not None:
        stmt = stmt.where(PatientDisease.status == status_filter)
    elif not include_cancelled:
        stmt = stmt.where(PatientDisease.status != "cancelled")

    records = db.scalars(stmt).all()
    return [PatientDiseaseOut.from_orm_joined(rec) for rec in records]


@router.get("/{record_id}", response_model=PatientDiseaseOut)
def get_patient_disease(record_id: int, db: Session = Depends(get_db)) -> PatientDiseaseOut:
    record = _get_joined_record(db, record_id)
    if record is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="RECORD_NOT_FOUND",
            detail=f"ไม่พบประวัติการวินิจฉัยรหัส {record_id}",
        )
    return PatientDiseaseOut.from_orm_joined(record)


@router.patch("/{record_id}", response_model=PatientDiseaseOut)
def update_patient_disease(
    record_id: int, payload: PatientDiseaseUpdate, db: Session = Depends(get_db)
) -> PatientDiseaseOut:
    record = _get_joined_record(db, record_id)
    if record is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="RECORD_NOT_FOUND",
            detail=f"ไม่พบประวัติการวินิจฉัยรหัส {record_id}",
        )

    # BR-05: Cancelled records are immutable
    if record.status == "cancelled":
        raise AppError(
            status_code=409,
            error_layer="business_rule",
            error_code="RECORD_ALREADY_CANCELLED",
            detail=f"รายการวินิจฉัยรหัส {record_id} ถูกยกเลิกไปแล้ว ไม่สามารถแก้ไขได้ (BR-05)",
        )

    next_status = payload.status if payload.status is not None else record.status
    if "recovered_date" in payload.model_fields_set:
        next_recovered_date = payload.recovered_date
    elif next_status != "recovered":
        next_recovered_date = None
    else:
        next_recovered_date = record.recovered_date

    # BR-06: Validate recovered_date vs status and diagnosed_date
    if next_status == "recovered":
        if next_recovered_date is None:
            raise AppError(
                status_code=400,
                error_layer="business_rule",
                error_code="INVALID_RECOVERY_DATE",
                detail="เมื่อเปลี่ยนสถานะเป็น 'recovered' จำเป็นต้องระบุ recovered_date (BR-06)",
            )
        if next_recovered_date < record.diagnosed_date:
            raise AppError(
                status_code=400,
                error_layer="business_rule",
                error_code="INVALID_RECOVERY_DATE",
                detail=(
                    f"วันที่รักษาหาย ({next_recovered_date}) ต้องไม่เกิดก่อนวันที่วินิจฉัย "
                    f"({record.diagnosed_date}) (BR-06)"
                ),
            )
    else:
        if next_recovered_date is not None:
            raise AppError(
                status_code=400,
                error_layer="business_rule",
                error_code="INVALID_RECOVERY_DATE",
                detail="เมื่อสถานะไม่ใช่ 'recovered' ค่า recovered_date ต้องเป็น null (BR-06)",
            )

    # BR-02: Prevent transitioning back to 'active' if another active record exists for same pair
    if next_status == "active" and record.status != "active":
        other_active = db.scalar(
            select(PatientDisease).where(
                PatientDisease.patient_id == record.patient_id,
                PatientDisease.disease_id == record.disease_id,
                PatientDisease.status == "active",
                PatientDisease.record_id != record.record_id,
            )
        )
        if other_active is not None:
            raise AppError(
                status_code=409,
                error_layer="business_rule",
                error_code="ACTIVE_DIAGNOSIS_EXISTS",
                detail=(
                    f"ผู้ป่วยรหัส {record.patient_id} มีประวัติโรคนี้ในสถานะ active อื่นอยู่แล้ว "
                    f"(record_id={other_active.record_id}) (BR-02)"
                ),
            )

    if payload.severity is not None:
        record.severity = payload.severity
    record.status = next_status
    record.recovered_date = next_recovered_date
    if "notes" in payload.model_fields_set:
        record.notes = payload.notes
    record.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc

    refreshed = _get_joined_record(db, record_id)
    assert refreshed is not None
    return PatientDiseaseOut.from_orm_joined(refreshed)


@router.delete("/{record_id}", response_model=PatientDiseaseOut)
def cancel_patient_disease(record_id: int, db: Session = Depends(get_db)) -> PatientDiseaseOut:
    record = _get_joined_record(db, record_id)
    if record is None:
        raise AppError(
            status_code=404,
            error_layer="business_rule",
            error_code="RECORD_NOT_FOUND",
            detail=f"ไม่พบประวัติการวินิจฉัยรหัส {record_id}",
        )

    # BR-05: Soft cancellation only once
    if record.status == "cancelled":
        raise AppError(
            status_code=409,
            error_layer="business_rule",
            error_code="RECORD_ALREADY_CANCELLED",
            detail=f"รายการวินิจฉัยรหัส {record_id} ถูกยกเลิกไปแล้วก่อนหน้านี้ (BR-05)",
        )

    record.status = "cancelled"
    record.recovered_date = None
    record.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise parse_integrity_error(exc) from exc

    refreshed = _get_joined_record(db, record_id)
    assert refreshed is not None
    return PatientDiseaseOut.from_orm_joined(refreshed)
