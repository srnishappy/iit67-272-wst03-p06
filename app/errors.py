from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        error_layer: str,
        error_code: str,
        detail: str,
        constraint: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.error_layer = error_layer
        self.error_code = error_code
        self.detail = detail
        self.constraint = constraint
        super().__init__(detail)


def parse_integrity_error(exc: IntegrityError) -> AppError:
    """Translate PostgreSQL IntegrityError into a clean HTTP 409/400 AppError."""
    orig = exc.orig
    sqlstate = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    diag = getattr(orig, "diag", None)
    constraint = getattr(diag, "constraint_name", None) if diag is not None else None

    if sqlstate == "23503":  # foreign_key_violation (ON DELETE RESTRICT / invalid FK)
        return AppError(
            status_code=409,
            error_layer="database",
            error_code="REFERENCED_RECORD_EXISTS",
            constraint=constraint,
            detail=(
                "ไม่สามารถลบข้อมูลหลักได้ เนื่องจากยังมีประวัติการวินิจฉัยในตาราง "
                "patient_diseases อ้างอิงอยู่ (BR-03: ON DELETE RESTRICT)"
            ),
        )

    if sqlstate == "23505":  # unique_violation
        if constraint == "uq_patients_hn":
            return AppError(
                status_code=409,
                error_layer="database",
                error_code="DUPLICATE_HN",
                constraint=constraint,
                detail="รหัสผู้ป่วย (hn) นี้มีอยู่ในระบบแล้ว (BR-07)",
            )
        if constraint == "uq_diseases_code":
            return AppError(
                status_code=409,
                error_layer="database",
                error_code="DUPLICATE_DISEASE_CODE",
                constraint=constraint,
                detail="รหัสโรค (disease_code) นี้มีอยู่ในระบบแล้ว (BR-07)",
            )
        if constraint == "uq_patient_disease_date":
            return AppError(
                status_code=409,
                error_layer="database",
                error_code="DUPLICATE_DIAGNOSIS_SAME_DAY",
                constraint=constraint,
                detail="ผู้ป่วยคนเดิมมีบันทึกวินิจฉัยโรคเดิมในวันเดียวกันแล้ว (BR-01)",
            )
        if constraint == "uq_active_patient_disease":
            return AppError(
                status_code=409,
                error_layer="database",
                error_code="ACTIVE_DIAGNOSIS_EXISTS",
                constraint=constraint,
                detail="ผู้ป่วยคนเดิมยังมีรายการโรคนี้ในสถานะ active ค้างอยู่ (BR-02)",
            )
        return AppError(
            status_code=409,
            error_layer="database",
            error_code="UNIQUE_CONSTRAINT_VIOLATION",
            constraint=constraint,
            detail="ข้อมูลซ้ำกับข้อจำกัด UNIQUE ในฐานข้อมูล",
        )

    if sqlstate == "23514":  # check_violation
        return AppError(
            status_code=400,
            error_layer="database",
            error_code="CHECK_CONSTRAINT_VIOLATION",
            constraint=constraint,
            detail=f"ข้อมูลไม่ผ่านข้อจำกัด CHECK ของฐานข้อมูล ({constraint or 'unknown'})",
        )

    return AppError(
        status_code=409,
        error_layer="database",
        error_code="DATABASE_INTEGRITY_ERROR",
        constraint=constraint,
        detail="เกิดข้อผิดพลาดด้านความสมบูรณ์ของข้อมูลในฐานข้อมูล",
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        body: dict[str, Any] = {
            "error_layer": exc.error_layer,
            "error_code": exc.error_code,
            "detail": exc.detail,
        }
        if exc.constraint:
            body["constraint"] = exc.constraint
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        formatted_errors = [
            {
                "field": ".".join(str(loc) for loc in err.get("loc", [])),
                "message": err.get("msg", "Invalid value"),
                "type": err.get("type", "validation_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error_layer": "validation",
                "error_code": "VALIDATION_ERROR",
                "detail": "ข้อมูลนำเข้าไม่ผ่านการตรวจสอบรูปแบบหรือเงื่อนไขพื้นฐาน",
                "errors": formatted_errors,
            },
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_request: Request, exc: IntegrityError) -> JSONResponse:
        translated = parse_integrity_error(exc)
        body: dict[str, Any] = {
            "error_layer": translated.error_layer,
            "error_code": translated.error_code,
            "detail": translated.detail,
        }
        if translated.constraint:
            body["constraint"] = translated.constraint
        return JSONResponse(status_code=translated.status_code, content=body)
