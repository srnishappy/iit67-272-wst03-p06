from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.errors import register_exception_handlers
from app.routers import diseases, patient_diseases, patients

app = FastAPI(
    title=settings.app_title,
    version="1.0.0",
    description=(
        "IIT67-272 ใบงานที่ 3 — หัวข้อที่ 6 (P06): ระบบจัดการผู้ป่วยและโรค "
        "(Patients, Diseases, Patient_Diseases) พร้อม PostgreSQL 16 และ Docker Compose"
    ),
)

register_exception_handlers(app)

app.include_router(patients.router)
app.include_router(diseases.router)
app.include_router(patient_diseases.router)


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)) -> JSONResponse:
    try:
        db.execute(text("SELECT 1"))
        return JSONResponse(status_code=200, content={"status": "ok", "database": "connected"})
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "error_layer": "database",
                "error_code": "DATABASE_UNAVAILABLE",
                "detail": "ไม่สามารถเชื่อมต่อฐานข้อมูล PostgreSQL ได้",
            },
        )
