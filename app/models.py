from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (
        UniqueConstraint("hn", name="uq_patients_hn"),
        CheckConstraint("hn ~ '^HN-[0-9]{4,8}$'", name="ck_patients_hn_format"),
        CheckConstraint("char_length(trim(full_name)) >= 2", name="ck_patients_full_name"),
        CheckConstraint(
            "date_of_birth >= DATE '1900-01-01' AND date_of_birth <= CURRENT_DATE",
            name="ck_patients_dob",
        ),
        CheckConstraint("gender IN ('M', 'F', 'O')", name="ck_patients_gender"),
        CheckConstraint(
            "blood_type IS NULL OR blood_type IN ('A', 'B', 'AB', 'O')",
            name="ck_patients_blood_type",
        ),
    )

    patient_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hn: Mapped[str] = mapped_column(String(12), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[str] = mapped_column(String(1), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    blood_type: Mapped[str | None] = mapped_column(String(3), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    diagnoses: Mapped[list["PatientDisease"]] = relationship(
        back_populates="patient", passive_deletes=True
    )


class Disease(Base):
    __tablename__ = "diseases"
    __table_args__ = (
        UniqueConstraint("disease_code", name="uq_diseases_code"),
        CheckConstraint(
            "disease_code ~ '^[A-Z][0-9]{2}(\\.[0-9A-Z]{1,4})?$'",
            name="ck_diseases_code_format",
        ),
        CheckConstraint("char_length(trim(disease_name)) >= 2", name="ck_diseases_name"),
        CheckConstraint(
            "category IN ('Infectious', 'Chronic', 'Respiratory', 'Cardiovascular', 'Metabolic', 'Other')",
            name="ck_diseases_category",
        ),
    )

    disease_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    disease_code: Mapped[str] = mapped_column(String(16), nullable=False)
    disease_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    is_chronic: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    diagnoses: Mapped[list["PatientDisease"]] = relationship(
        back_populates="disease", passive_deletes=True
    )


class PatientDisease(Base):
    __tablename__ = "patient_diseases"
    __table_args__ = (
        UniqueConstraint("patient_id", "disease_id", "diagnosed_date", name="uq_patient_disease_date"),
        CheckConstraint("diagnosed_date <= CURRENT_DATE", name="ck_pd_diagnosed_date"),
        CheckConstraint("severity IN ('mild', 'moderate', 'severe', 'critical')", name="ck_pd_severity"),
        CheckConstraint(
            "status IN ('active', 'recovered', 'chronic', 'cancelled')",
            name="ck_pd_status",
        ),
        CheckConstraint(
            "recovered_date IS NULL OR recovered_date >= diagnosed_date",
            name="ck_pd_recovered_after_diagnosed",
        ),
        CheckConstraint(
            "(status = 'recovered' AND recovered_date IS NOT NULL) "
            "OR (status <> 'recovered' AND recovered_date IS NULL)",
            name="ck_pd_recovered_date_status",
        ),
        Index(
            "uq_active_patient_disease",
            "patient_id",
            "disease_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index("idx_patient_diseases_patient_id", "patient_id"),
        Index("idx_patient_diseases_disease_id", "disease_id"),
    )

    record_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.patient_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    disease_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("diseases.disease_id", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
    )
    diagnosed_date: Mapped[date] = mapped_column(Date, nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, server_default=text("'active'"))
    recovered_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    patient: Mapped[Patient] = relationship(back_populates="diagnoses")
    disease: Mapped[Disease] = relationship(back_populates="diagnoses")
