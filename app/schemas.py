from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

GenderType = Literal["M", "F", "O"]
BloodType = Literal["A", "B", "AB", "O"]
DiseaseCategory = Literal[
    "Infectious", "Chronic", "Respiratory", "Cardiovascular", "Metabolic", "Other"
]
SeverityType = Literal["mild", "moderate", "severe", "critical"]
WritableStatusType = Literal["active", "recovered", "chronic"]
DiagnosisStatusType = Literal["active", "recovered", "chronic", "cancelled"]


# =========================
# Patients Schemas
# =========================
class PatientCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    hn: str = Field(..., pattern=r"^HN-[0-9]{4,8}$", examples=["HN-0004"])
    full_name: str = Field(..., min_length=2, max_length=120, examples=["กิตติพงษ์ แสงทอง"])
    date_of_birth: date = Field(..., examples=["1998-07-15"])
    gender: GenderType = Field(..., examples=["M"])
    phone: str | None = Field(default=None, max_length=20, examples=["082-333-4444"])
    blood_type: BloodType | None = Field(default=None, examples=["B"])

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: date) -> date:
        if v < date(1900, 1, 1) or v > date.today():
            raise ValueError("date_of_birth ต้องอยู่ระหว่าง 1900-01-01 ถึงวันปัจจุบัน")
        return v


class PatientUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(..., min_length=2, max_length=120, examples=["กิตติพงษ์ แสงทอง (แก้ไข)"])
    date_of_birth: date = Field(..., examples=["1998-07-15"])
    gender: GenderType = Field(..., examples=["M"])
    phone: str | None = Field(default=None, max_length=20, examples=["082-999-8888"])
    blood_type: BloodType | None = Field(default=None, examples=["AB"])

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: date) -> date:
        if v < date(1900, 1, 1) or v > date.today():
            raise ValueError("date_of_birth ต้องอยู่ระหว่าง 1900-01-01 ถึงวันปัจจุบัน")
        return v


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    patient_id: int
    hn: str
    full_name: str
    date_of_birth: date
    gender: str
    phone: str | None
    blood_type: str | None
    created_at: datetime


class PatientDeleteOut(BaseModel):
    message: str
    deleted_patient_id: int


# =========================
# Diseases Schemas
# =========================
class DiseaseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    disease_code: str = Field(
        ..., pattern=r"^[A-Z][0-9]{2}(\.[0-9A-Z]{1,4})?$", examples=["A90"]
    )
    disease_name: str = Field(..., min_length=2, max_length=150, examples=["Dengue Fever"])
    category: DiseaseCategory = Field(..., examples=["Infectious"])
    is_chronic: bool = Field(default=False, examples=[False])
    description: str | None = Field(
        default=None, examples=["โรคไข้เลือดออกจากเชื้อไวรัสเดงกี พาหะโดยยุงลาย"]
    )


class DiseaseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    disease_name: str = Field(..., min_length=2, max_length=150, examples=["Dengue Fever (Classic)"])
    category: DiseaseCategory = Field(..., examples=["Infectious"])
    is_chronic: bool = Field(..., examples=[False])
    description: str | None = Field(default=None)


class DiseaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    disease_id: int
    disease_code: str
    disease_name: str
    category: str
    is_chronic: bool
    description: str | None
    created_at: datetime


class DiseaseDeleteOut(BaseModel):
    message: str
    deleted_disease_id: int


# =========================
# Patient_Diseases (Join Table) Schemas
# =========================
class PatientDiseaseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    patient_id: int = Field(..., gt=0, examples=[3])
    disease_id: int = Field(..., gt=0, examples=[3])
    diagnosed_date: date = Field(..., examples=["2026-03-15"])
    severity: SeverityType = Field(..., examples=["moderate"])
    status: WritableStatusType = Field(default="active", examples=["active"])
    recovered_date: date | None = Field(default=None, examples=[None])
    notes: str | None = Field(default=None, examples=["ตรวจพบความดันสูง 150/95 mmHg"])

    @field_validator("diagnosed_date")
    @classmethod
    def validate_diagnosed_date(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("diagnosed_date ต้องไม่เป็นวันในอนาคต")
        return v

    @field_validator("recovered_date")
    @classmethod
    def validate_recovered_date_not_future(cls, v: date | None) -> date | None:
        if v is not None and v > date.today():
            raise ValueError("recovered_date ต้องไม่เป็นวันในอนาคต")
        return v

    @model_validator(mode="after")
    def validate_status_recovered_pair(self) -> "PatientDiseaseCreate":
        if self.status == "recovered" and self.recovered_date is None:
            raise ValueError("เมื่อ status เป็น 'recovered' จำเป็นต้องระบุ recovered_date (BR-06)")
        if self.status != "recovered" and self.recovered_date is not None:
            raise ValueError("เมื่อ status ไม่ใช่ 'recovered' ค่า recovered_date ต้องเป็น null (BR-06)")
        return self


class PatientDiseaseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    severity: SeverityType | None = Field(default=None, examples=["mild"])
    status: WritableStatusType | None = Field(default=None, examples=["recovered"])
    recovered_date: date | None = Field(default=None, examples=["2026-03-22"])
    notes: str | None = Field(default=None, examples=["อาการหายเป็นปกติ หยุดยาได้"])

    @field_validator("recovered_date")
    @classmethod
    def validate_recovered_date_not_future(cls, v: date | None) -> date | None:
        if v is not None and v > date.today():
            raise ValueError("recovered_date ต้องไม่เป็นวันในอนาคต")
        return v

    @model_validator(mode="after")
    def validate_non_empty_patch(self) -> "PatientDiseaseUpdate":
        if not self.model_fields_set:
            raise ValueError("กรุณาระบุฟิลด์ที่ต้องการแก้ไขอย่างน้อย 1 ฟิลด์")
        return self


class PatientDiseaseOut(BaseModel):
    record_id: int
    patient_id: int
    patient_hn: str
    patient_name: str
    disease_id: int
    disease_code: str
    disease_name: str
    disease_category: str
    diagnosed_date: date
    severity: str
    status: DiagnosisStatusType
    recovered_date: date | None
    notes: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm_joined(cls, record: object) -> "PatientDiseaseOut":
        return cls(
            record_id=record.record_id,
            patient_id=record.patient_id,
            patient_hn=record.patient.hn,
            patient_name=record.patient.full_name,
            disease_id=record.disease_id,
            disease_code=record.disease.disease_code,
            disease_name=record.disease.disease_name,
            disease_category=record.disease.category,
            diagnosed_date=record.diagnosed_date,
            severity=record.severity,
            status=record.status,
            recovered_date=record.recovered_date,
            notes=record.notes,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
