# IIT67-272 ใบงานที่ 3 — หัวข้อที่ 6 (P06): ระบบจัดการผู้ป่วยและโรค

ระบบ Backend REST API สำหรับจัดการข้อมูลผู้ป่วย (`patients`), ข้อมูลโรค (`diseases`), และประวัติการวินิจฉัยโรคของผู้ป่วย (`patient_diseases`) พัฒนาด้วย **Python 3.12 + FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Docker Compose** ตามแนวทาง Requirements-Driven CRUD

## โครงสร้างโปรเจกต์
```text
iit67-272-wst03-p06/
├── app/
│   ├── main.py              # FastAPI entrypoint + /health + exception handlers
│   ├── config.py            # โหลดการตั้งค่าจาก environment variables (.env)
│   ├── database.py          # SQLAlchemy Engine & SessionLocal
│   ├── errors.py            # แปลงข้อผิดพลาด validation / business_rule / database -> HTTP
│   ├── models.py            # ORM Models (3NF: Patient, Disease, PatientDisease)
│   ├── schemas.py           # Pydantic v2 Request/Response Schemas + Validation
│   └── routers/
│       ├── patients.py          # CRUD ตารางหลักที่ 1 (Patients)
│       ├── diseases.py          # CRUD ตารางหลักที่ 2 (Diseases)
│       └── patient_diseases.py  # CRUD ตารางเชื่อม (Patient_Diseases) พร้อม SQL JOIN
├── db/
│   └── init.sql             # PostgreSQL DDL (PK, FK, UNIQUE, CHECK, Partial Index) + Seed Data
├── docs/
│   ├── SRS.md               # งานที่ 1: Software Requirements Specification
│   └── DATABASE_DESIGN.md   # งานที่ 2: Normalization (1NF-3NF), ER Diagram, Data Dictionary
├── scripts/
│   ├── run_tests.py         # สคริปต์ทดสอบอัตโนมัติครบ TC-01..TC-20
│   └── generate_er_diagram.py
├── Dockerfile
├── docker-compose.yml       # รัน PostgreSQL + FastAPI พร้อม named volume (p06_pgdata)
├── .env.example             # ตัวอย่างการตั้งค่าเชื่อมต่อ (ไม่เปิดเผยรหัสผ่านจริง)
└── requirements.txt
```

## วิธีเริ่มต้นระบบบน Docker
1. เปิดโปรแกรม **Docker Desktop** ให้พร้อมทำงาน
2. ตรวจสอบไฟล์ `.env` (สร้างจาก `.env.example` แล้ว)
3. รันคำสั่งในโฟลเดอร์โปรเจกต์:
   ```powershell
   docker compose up -d --build
   ```
4. ตรวจสอบสถานะ Container:
   ```powershell
   docker compose ps
   ```
5. เปิดทดสอบ API ผ่านเบราว์เซอร์ (Swagger UI):
   * **Swagger UI:** `http://localhost:8000/docs`
   * **Health Check:** `http://localhost:8000/health`

## ทดสอบความคงอยู่ของข้อมูลด้วย Docker Volume (NFR-03)
```powershell
# หยุดและลบ container โดยคง named volume (p06_pgdata) ไว้ — ห้ามใส่ -v
docker compose down
# เริ่มบริการใหม่
docker compose up -d
```

## คู่มือเตรียมตอบคำถาม 3 ข้อก่อนส่งงาน (หน้า 8 ของใบงาน)
1. **กติกาหนึ่งข้อใน SRS เชื่อมไปยังฟิลด์หรือ constraint ใด และพิสูจน์ด้วยกรณีทดสอบใด?**
   * ตัวอย่างที่ 1: **BR-03** (ห้ามลบผู้ป่วยหรือโรคที่มีประวัติอ้างอิง) -> เชื่อมกับ `FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE RESTRICT` และ `fk_patient_diseases_disease` -> พิสูจน์ด้วย **TC-17** และ **TC-18** (ได้ HTTP 409, `error_layer: "database"`, และข้อมูลยังคงอยู่เมื่อ `GET` กลับ)
   * ตัวอย่างที่ 2: **BR-02** (ห้ามมีรายการ `active` ของโรคเดิมซ้อนกัน) -> เชื่อมกับ `status` + Partial Unique Index `uq_active_patient_disease (patient_id, disease_id) WHERE status = 'active'` -> พิสูจน์ด้วย **TC-15** (ได้ HTTP 409 และจำนวนแถวไม่เพิ่ม)
2. **ถ้าเอาตารางเชื่อม (`patient_diseases`) ออก จะสูญเสียข้อมูลหรือกติกาอะไร?**
   * ไม่สามารถรองรับความสัมพันธ์แบบ Many-to-Many (ผู้ป่วย 1 คนเป็นหลายโรค / 1 โรคเกิดกับผู้ป่วยหลายคน) โดยไม่เกิดข้อมูลซ้ำได้ และจะสูญเสียข้อมูลเฉพาะเหตุการณ์ทั้งหมด ได้แก่ `diagnosed_date`, `severity`, `status`, `recovered_date`, `notes` รวมถึงไม่สามารถบังคับกติกา BR-01, BR-02, BR-04, BR-05, BR-06 ได้
3. **เมื่อคำขอไม่สำเร็จ ระบบตัดสินใจในขั้น validation, business rule หรือฐานข้อมูล และทราบจากหลักฐานใด?**
   * แยกได้ชัดเจนจาก HTTP Status Code และฟิลด์ `error_layer` / `error_code` / `constraint` ใน JSON Response:
     * **Validation (Pydantic/FastAPI):** HTTP `422`, `error_layer: "validation"` (เช่น TC-13 รูปแบบ `hn` หรือ `gender` ผิด — ถูกปฏิเสธก่อนเข้า router/DB)
     * **Business Rule (Application Service):** HTTP `400`/`404`/`409`, `error_layer: "business_rule"` (เช่น TC-14 รหัสผู้ป่วยไม่มีอยู่, TC-16 `diagnosed_date < date_of_birth`, TC-19 แก้รายการที่ `cancelled` แล้ว)
     * **Database Constraint (PostgreSQL):** HTTP `409`, `error_layer: "database"` พร้อมระบุชื่อ `constraint` จาก `IntegrityError` (เช่น TC-17/TC-18 ชน `fk_patient_diseases_patient` / `fk_patient_diseases_disease` ของ `ON DELETE RESTRICT` แล้วแอป rollback และแปลงเป็น 409)
