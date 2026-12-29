# Software Requirements Specification (SRS)
## ระบบจัดการผู้ป่วยและโรค (Patient & Disease Management System — P06)
**รายวิชา:** IIT67-272 การพัฒนาสถาปัตยกรรมซอฟต์แวร์ส่วนหลัง (ใบงานที่ 3)  
**เทคโนโลยีหลัก:** Python 3.12 + FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Docker Compose  

---

## 1. วัตถุประสงค์และขอบเขต (Purpose & Scope)

### 1.1 ปัญหาที่แก้ไข
ในคลินิกหรือโรงพยาบาลขนาดเล็ก การจดบันทึกประวัติผู้ป่วยและโรคที่ตรวจพบลงในไฟล์ตารางหรือเอกสารแผ่นเดียวทำให้เกิดข้อมูลซ้ำซ้อน (เช่น ชื่อผู้ป่วย วันเกิด และรหัสโรคถูกพิมพ์ซ้ำทุกครั้งที่มารักษา) เสี่ยงต่อความไม่สอดคล้องของข้อมูล (Update/Delete Anomaly) และไม่สามารถตรวจสอบประวัติการเจ็บป่วยซ้ำหลายครั้งหรือสถานะการรักษาปัจจุบันได้อย่างแม่นยำ

### 1.2 ผู้ใช้งานเป้าหมาย
* **เจ้าหน้าที่เวชระเบียน / แพทย์ (Clinic Staff / Administrator)** — ใช้งานผ่าน Backend REST API เพื่อลงทะเบียนผู้ป่วย จัดการฐานข้อมูลโรค บันทึกการวินิจฉัย ติดตามสถานะการรักษา และตรวจสอบประวัติโรคของผู้ป่วย

### 1.3 สิ่งที่ระบบรองรับ
ระบบรองรับการจัดการข้อมูลเชิงสัมพันธ์ (RDBMS) ครบทั้ง CRUD (Create, Read, Update, Delete) สำหรับ 3 ทรัพยากรหลัก:
1. **ผู้ป่วย (`Patients`)** — จัดการทะเบียนประวัติผู้ป่วย (รหัส HN, ชื่อ-นามสกุล, วันเกิด, เพศ, เบอร์โทร, หมู่เลือด)
2. **โรค (`Diseases`)** — จัดการรายการโรคมาตรฐาน (รหัสโรค ICD-10, ชื่อโรค, กลุ่มโรค, สถานะโรคเรื้อรัง, คำอธิบาย)
3. **ประวัติการวินิจฉัยโรคของผู้ป่วย (`Patient_Diseases`)** — ตารางเชื่อมแบบหลายต่อหลาย (Many-to-Many) เก็บเหตุการณ์การวินิจฉัยแต่ละครั้ง (วันที่วินิจฉัย, ระดับความรุนแรง, สถานะการรักษา, วันที่รักษาหาย, หมายเหตุ) พร้อมแสดงข้อมูลเชื่อมโยงจากตาราง `Patients` และ `Diseases` เมื่อเรียกดู

### 1.4 ข้อสมมติเพื่อจำกัดขอบเขต (Assumptions & Constraints)
* ระบบโฟกัสที่ Backend API และฐานข้อมูลเชิงสัมพันธ์ (ไม่รวม Frontend UI, ระบบยืนยันตัวตน/สิทธิ์ผู้ใช้, และระบบนัดหมายหรือจ่ายยา)
* 1 ระเบียนในตาราง `patient_diseases` แทน **เหตุการณ์การวินิจฉัยโรค 1 ครั้งของผู้ป่วย 1 คนต่อ 1 โรค**
* ผู้ป่วย 1 คนสามารถเป็นได้หลายโรค และ 1 โรคสามารถเกิดกับผู้ป่วยได้หลายคน รวมถึงผู้ป่วยคนเดิมสามารถเป็นโรคเดิมซ้ำในคนละวันได้ หากเคสเดิมปิดการรักษา (`recovered`) หรือถูกยกเลิก (`cancelled`) แล้ว

---

## 2. คำถามก่อนเริ่มออกแบบและการตัดสินใจเชิงสถาปัตยกรรม

| คำถามก่อนออกแบบ | การตัดสินใจของระบบ P06 |
| :--- | :--- |
| 1. ระเบียน 1 แถวในตารางเชื่อมแทนเหตุการณ์ใด และอ้างถึงเอนทิตีหลักใดบ้าง? | แทนเหตุการณ์ **การวินิจฉัยและติดตามการรักษาโรคของผู้ป่วย 1 ครั้ง (Diagnosis Episode)** อ้างถึง `patients.patient_id` และ `diseases.disease_id` |
| 2. คู่เดิมเกิดซ้ำได้หรือไม่? ใช้ข้อมูลใดแยกเหตุการณ์? | **เกิดซ้ำได้ในคนละวัน** เช่น ป่วยโรคไข้หวัดใหญ่ซ้ำในปีถัดไป ใช้ Surrogate Key `record_id` เป็น PK และใช้ `diagnosed_date` ร่วมกับ `(patient_id, disease_id)` แยกเหตุการณ์ พร้อมจำกัดห้ามซ้ำในวันเดียวกันและห้ามมีสถานะ `active` ซ้อนกัน |
| 3. ถ้าลบข้อมูลหลักที่ยังมีประวัติอ้างอิง ระบบดำเนินการอย่างไร? | **ปฏิเสธการลบ (`ON DELETE RESTRICT` -> HTTP 409 Conflict)** สำหรับ `patients` และ `diseases` เพื่อรักษาประวัติเวชระเบียน ส่วน `patient_diseases` ใช้การ **ยกเลิกเชิงสถานะ (Soft Cancel -> `status = 'cancelled'`)** โดยคงแถวและ FK ไว้ตรวจสอบย้อนหลัง |
| 4. ข้อใดใช้คีย์/constraint บังคับได้ และข้อใดต้องตรวจเพิ่มในแอป/transaction? | **DB Constraint:** PK, FK (`ON DELETE RESTRICT`), `UNIQUE(hn)`, `UNIQUE(disease_code)`, `UNIQUE(patient_id, disease_id, diagnosed_date)`, Partial Unique Index (`WHERE status = 'active'`), `CHECK` constraints<br>**App/Transaction:** รูปแบบฟิลด์ (Pydantic), ตรวจความมีอยู่ของ FK เพื่อแยก `404` จาก `409`, ตรวจข้ามตาราง (`diagnosed_date >= patient.date_of_birth`), และตรวจ state transition ห้ามแก้ไข/ยกเลิกซ้ำรายการที่ `cancelled` แล้ว |

---

## 3. Functional Requirements (FR)

### 3.1 ทรัพยากรผู้ป่วย (`Patients`)
* **FR-01 (Create Patient):** เมื่อส่งคำขอสร้างผู้ป่วยพร้อม `hn`, `full_name`, `date_of_birth`, `gender` ที่ถูกต้อง (และ `phone`, `blood_type` ถ้ามี) ระบบต้องสร้างระเบียนใหม่ 1 แถวในตาราง `patients` และตอบ **HTTP 201** พร้อมข้อมูลผู้ป่วยและ `patient_id` ที่สร้างขึ้น หากรูปแบบไม่ถูกต้องตอบ **HTTP 422** หาก `hn` ซ้ำตอบ **HTTP 409**
* **FR-02 (Read Patients):** เมื่อเรียกดูรายการผู้ป่วยทั้งหมด (รองรับตัวกรอง `?search=` ค้นจาก `hn` หรือ `full_name`) ระบบต้องตอบ **HTTP 200** พร้อมรายการผู้ป่วย และเมื่อระบุ `patient_id` ต้องตอบ **HTTP 200** พร้อมข้อมูลผู้ป่วยนั้น หากไม่พบ `patient_id` ตอบ **HTTP 404**
* **FR-03 (Update Patient):** เมื่อส่งคำขอแก้ไขข้อมูลผู้ป่วย (`full_name`, `date_of_birth`, `gender`, `phone`, `blood_type`) สำหรับ `patient_id` ที่มีอยู่ ระบบต้องอัปเดตข้อมูลและตอบ **HTTP 200** พร้อมข้อมูลล่าสุด หากไม่พบตอบ **HTTP 404** หากแก้ `date_of_birth` ให้ช้ากว่า `diagnosed_date` ของประวัติที่มีอยู่ตอบ **HTTP 400** หาก validation ไม่ผ่านตอบ **HTTP 422**
* **FR-04 (Delete Patient):** เมื่อส่งคำขอลบผู้ป่วยที่ไม่มีประวัติอ้างอิงใน `patient_diseases` ระบบต้องลบระเบียนออกจาก `patients` และตอบ **HTTP 200** พร้อมยืนยันการลบ หากไม่พบตอบ **HTTP 404** หากยังมีประวัติอ้างอิงใน `patient_diseases` ต้องปฏิเสธและตอบ **HTTP 409** โดยคงระเบียนไว้เท่าเดิม (BR-03)

### 3.2 ทรัพยากรโรค (`Diseases`)
* **FR-05 (Create Disease):** เมื่อส่งคำขอสร้างข้อมูลโรคพร้อม `disease_code`, `disease_name`, `category`, `is_chronic` (และ `description` ถ้ามี) ระบบต้องสร้างระเบียนใหม่ในตาราง `diseases` และตอบ **HTTP 201** พร้อม `disease_id` หาก validation ไม่ผ่านตอบ **HTTP 422** หาก `disease_code` ซ้ำตอบ **HTTP 409**
* **FR-06 (Read Diseases):** เมื่อเรียกดูรายการโรคทั้งหมด (รองรับตัวกรอง `?category=` และ `?is_chronic=`) ระบบต้องตอบ **HTTP 200** พร้อมรายการโรค และเมื่อระบุ `disease_id` ต้องตอบ **HTTP 200** พร้อมข้อมูลโรคนั้น หากไม่พบตอบ **HTTP 404**
* **FR-07 (Update Disease):** เมื่อส่งคำขอแก้ไขข้อมูลโรค (`disease_name`, `category`, `is_chronic`, `description`) สำหรับ `disease_id` ที่มีอยู่ ระบบต้องอัปเดตและตอบ **HTTP 200** หากไม่พบตอบ **HTTP 404** หาก validation ไม่ผ่านตอบ **HTTP 422**
* **FR-08 (Delete Disease):** เมื่อส่งคำขอลบโรคที่ไม่มีประวัติอ้างอิงใน `patient_diseases` ระบบต้องลบระเบียนออกจาก `diseases` และตอบ **HTTP 200** หากไม่พบตอบ **HTTP 404** หากยังมีประวัติอ้างอิงใน `patient_diseases` ต้องปฏิเสธและตอบ **HTTP 409** โดยคงระเบียนไว้เท่าเดิม (BR-03)

### 3.3 ทรัพยากรตารางเชื่อมประวัติการวินิจฉัย (`Patient_Diseases`)
* **FR-09 (Create Diagnosis Record):** เมื่อส่งคำขอบันทึกการวินิจฉัยพร้อม `patient_id`, `disease_id`, `diagnosed_date`, `severity`, `status` (และ `recovered_date`, `notes` ตามเงื่อนไข) ระบบต้องตรวจสอบความมีอยู่ของทั้งผู้ป่วยและโรค ตรวจกติกาธุรกิจ BR-01, BR-02, BR-04, BR-06 จากนั้นสร้างระเบียนใหม่ใน `patient_diseases` และตอบ **HTTP 201** พร้อมข้อมูลที่เชื่อมโยงชื่อผู้ป่วย (`patient_hn`, `patient_name`) และชื่อโรค (`disease_code`, `disease_name`) หากไม่พบรหัสผู้ป่วยหรือโรคตอบ **HTTP 404** หากผิดกติกาวันที่ตอบ **HTTP 400** หากซ้ำวันเดียวกันหรือมีรายการ `active` ค้างอยู่ตอบ **HTTP 409** หาก validation ไม่ผ่านตอบ **HTTP 422**
* **FR-10 (Read Diagnosis Records with Joined Info):** เมื่อเรียกดูรายการประวัติการวินิจฉัยทั้งหมด (รองรับ `?patient_id=`, `?disease_id=`, `?status=`, `?include_cancelled=false`) หรือเรียกดูรายตัวตาม `record_id` ระบบต้องทำ SQL JOIN กับ `patients` และ `diseases` เพื่อแสดงข้อมูลเชื่อมโยง (`patient_hn`, `patient_name`, `disease_code`, `disease_name`, `disease_category`) และตอบ **HTTP 200** หากไม่พบ `record_id` ตอบ **HTTP 404**
* **FR-11 (Update Diagnosis Record):** เมื่อส่งคำขอแก้ไขรายการวินิจฉัย (`severity`, `status`, `recovered_date`, `notes`) สำหรับ `record_id` ที่ยังไม่ถูกยกเลิก ระบบต้องตรวจกติกา BR-02, BR-05, BR-06 บันทึกการเปลี่ยนแปลง ปรับ `updated_at` และตอบ **HTTP 200** พร้อมข้อมูลเชื่อมโยงล่าสุด หากไม่พบตอบ **HTTP 404** หากรายการเดิมเป็น `cancelled` หรือเปลี่ยนเป็น `active` ชนรายการ `active` อื่นตอบ **HTTP 409** หาก `recovered_date` ไม่สอดคล้องตอบ **HTTP 400** หรือ **HTTP 422**
* **FR-12 (Delete / Cancel Diagnosis Record):** เมื่อส่งคำขอลบรายการวินิจฉัยด้วย `DELETE /api/v1/patient-diseases/{record_id}` ระบบต้องทำการ **ยกเลิกเชิงสถานะ (Soft Cancel)** โดยปรับ `status = 'cancelled'`, ตั้ง `recovered_date = NULL`, ปรับ `updated_at` โดยยังคงระเบียนและการอ้างอิง FK ไว้ในฐานข้อมูล และตอบ **HTTP 200** พร้อมข้อมูลที่อัปเดต หากไม่พบตอบ **HTTP 404** หากรายการนั้นถูกยกเลิกไปแล้วตอบ **HTTP 409** (BR-05)

---

## 4. Business Rules (BR)

| รหัส | กติกาธุรกิจ | ชั้นที่บังคับใช้ (Enforcement Layer) | ผลเมื่อฝ่าฝืน |
| :--- | :--- | :--- | :--- |
| **BR-01** | ผู้ป่วยคนเดิมไม่สามารถถูกบันทึกวินิจฉัยโรคเดิมซ้ำในวันเดียวกันได้ | Database (`UNIQUE(patient_id, disease_id, diagnosed_date)`) + Application Service | HTTP 409 Conflict (`DUPLICATE_DIAGNOSIS_SAME_DAY`) |
| **BR-02** | ผู้ป่วยคนเดิมไม่สามารถมีประวัติโรคเดิมในสถานะ `active` ซ้อนกันเกิน 1 รายการในเวลาเดียวกัน (ต้องปิดเคสเดิมเป็น `recovered` หรือ `cancelled` ก่อนจึงเปิดเคสใหม่ได้) | Application Transaction + Database Partial Unique Index (`WHERE status = 'active'`) | HTTP 409 Conflict (`ACTIVE_DIAGNOSIS_EXISTS`) |
| **BR-03** | ห้ามลบผู้ป่วย (`patients`) หรือโรค (`diseases`) ที่ยังมีระเบียนอ้างถึงใน `patient_diseases` | Database (`FK ... ON DELETE RESTRICT`) + Application Service | HTTP 409 Conflict (`REFERENCED_RECORD_EXISTS`) |
| **BR-04** | วันที่วินิจฉัย (`diagnosed_date`) ต้องไม่เกิดก่อนวันเกิดของผู้ป่วย (`patient.date_of_birth`) และต้องไม่เกินวันปัจจุบัน | Validation Layer (`<= today` -> 422) + Application Cross-Table Check (`>= dob` -> 400) + Database (`CHECK`) | HTTP 400 Bad Request (`DIAGNOSED_BEFORE_BIRTH`) / HTTP 422 |
| **BR-05** | การลบใน `patient_diseases` คือการยกเลิกเชิงสถานะ (`status = 'cancelled'`) โดยคงระเบียนและ FK ไว้เป็นประวัติ รายการที่ `cancelled` แล้วห้ามแก้ไขหรือยกเลิกซ้ำ และถูกซ่อนจากรายการปกติเว้นแต่ระบุ `include_cancelled=true` | Application Service Layer (Transaction) | HTTP 409 Conflict (`RECORD_ALREADY_CANCELLED`) |
| **BR-06** | เมื่อ `status = 'recovered'` ต้องระบุ `recovered_date` และต้องมีค่า `>= diagnosed_date` และ `<= today`; เมื่อ `status` เป็น `active`, `chronic`, หรือ `cancelled` ค่า `recovered_date` ต้องเป็น `NULL` | Validation Layer (Pydantic -> 422) + Application Service (เทียบ `diagnosed_date` -> 400) + Database (`CHECK`) | HTTP 422 / HTTP 400 Bad Request (`INVALID_RECOVERY_DATE`) |
| **BR-07** | รหัสผู้ป่วย (`hn`) ต้องไม่ซ้ำกันใน `patients` และรหัสโรค (`disease_code`) ต้องไม่ซ้ำกันใน `diseases` | Database (`UNIQUE`) + Application Service | HTTP 409 Conflict (`DUPLICATE_HN` / `DUPLICATE_DISEASE_CODE`) |

---

## 5. Data Requirements

* **ข้อมูลที่จำเป็น (NOT NULL):**
  * `patients`: `hn`, `full_name`, `date_of_birth`, `gender`, `created_at`
  * `diseases`: `disease_code`, `disease_name`, `category`, `is_chronic`, `created_at`
  * `patient_diseases`: `patient_id`, `disease_id`, `diagnosed_date`, `severity`, `status`, `created_at`, `updated_at`
* **ความหมายของค่าว่าง (`NULL`):**
  * `patients.phone = NULL` หมายถึง ผู้ป่วยไม่ได้แจ้งเบอร์โทรศัพท์ติดต่อ
  * `patients.blood_type = NULL` หมายถึง ยังไม่มีผลตรวจยืนยันหมู่เลือด
  * `diseases.description = NULL` หมายถึง ไม่มีคำอธิบายเพิ่มเติมของโรค
  * `patient_diseases.recovered_date = NULL` หมายถึง การรักษายังไม่สิ้นสุดแบบหายขาด (`active`, `chronic`) หรือรายการถูกยกเลิก (`cancelled`)
  * `patient_diseases.notes = NULL` หมายถึง ไม่มีบันทึกเพิ่มเติมจากแพทย์
* **ข้อจำกัดด้านรูปแบบ ค่า และช่วงเวลา:**
  * `hn`: ตรงรูปแบบ `^HN-[0-9]{4,8}$` (เช่น `HN-0001`)
  * `disease_code`: ตรงรูปแบบ ICD-10 `^[A-Z][0-9]{2}(\.[0-9A-Z]{1,4})?$` (เช่น `J10.1`, `E11.9`, `I10`)
  * `gender`: รับเฉพาะ `M`, `F`, `O`
  * `blood_type`: รับเฉพาะ `A`, `B`, `AB`, `O` หรือ `null`
  * `category`: รับเฉพาะ `Infectious`, `Chronic`, `Respiratory`, `Cardiovascular`, `Metabolic`, `Other`
  * `severity`: รับเฉพาะ `mild`, `moderate`, `severe`, `critical`
  * `status`: รับเฉพาะ `active`, `recovered`, `chronic`, `cancelled` (ค่าเริ่มต้น `active`; การสร้างใหม่ไม่อนุญาตให้สร้างเป็น `cancelled` โดยตรง)
  * ช่วงวันที่: `1900-01-01 <= date_of_birth <= CURRENT_DATE`, `date_of_birth <= diagnosed_date <= CURRENT_DATE`, และเมื่อมีค่า `diagnosed_date <= recovered_date <= CURRENT_DATE`

---

## 6. API Contract

รูปแบบ Error Response มาตรฐานทุกกรณี:
```json
{
  "error_layer": "validation | business_rule | database",
  "error_code": "ERROR_CODE_STRING",
  "detail": "ข้อความอธิบายข้อผิดพลาด"
}
```

| Req. ID | Method / URI | Input (Path / Query / Body) | Success | Errors |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | `POST /api/v1/patients` | Body: `{hn, full_name, date_of_birth, gender, phone?, blood_type?}` | `201 Created` — Patient JSON (รวม `patient_id`) | `422` (validation), `409` (`DUPLICATE_HN`) |
| **FR-02** | `GET /api/v1/patients` | Query: `?search=` (optional) | `200 OK` — Array of Patient JSON | — |
| **FR-02** | `GET /api/v1/patients/{patient_id}` | Path: `patient_id: int` | `200 OK` — Patient JSON | `404` (`PATIENT_NOT_FOUND`), `422` |
| **FR-03** | `PUT /api/v1/patients/{patient_id}` | Path: `patient_id`, Body: `{full_name, date_of_birth, gender, phone?, blood_type?}` | `200 OK` — Updated Patient JSON | `404`, `400` (`DOB_AFTER_DIAGNOSIS`), `422` |
| **FR-04** | `DELETE /api/v1/patients/{patient_id}` | Path: `patient_id: int` | `200 OK` — `{message, deleted_patient_id}` | `404`, `409` (`REFERENCED_RECORD_EXISTS`) |
| **FR-05** | `POST /api/v1/diseases` | Body: `{disease_code, disease_name, category, is_chronic, description?}` | `201 Created` — Disease JSON (รวม `disease_id`) | `422` (validation), `409` (`DUPLICATE_DISEASE_CODE`) |
| **FR-06** | `GET /api/v1/diseases` | Query: `?category=`, `?is_chronic=` (optional) | `200 OK` — Array of Disease JSON | `422` |
| **FR-06** | `GET /api/v1/diseases/{disease_id}` | Path: `disease_id: int` | `200 OK` — Disease JSON | `404` (`DISEASE_NOT_FOUND`), `422` |
| **FR-07** | `PUT /api/v1/diseases/{disease_id}` | Path: `disease_id`, Body: `{disease_name, category, is_chronic, description?}` | `200 OK` — Updated Disease JSON | `404`, `422` |
| **FR-08** | `DELETE /api/v1/diseases/{disease_id}` | Path: `disease_id: int` | `200 OK` — `{message, deleted_disease_id}` | `404`, `409` (`REFERENCED_RECORD_EXISTS`) |
| **FR-09** | `POST /api/v1/patient-diseases` | Body: `{patient_id, disease_id, diagnosed_date, severity, status?, recovered_date?, notes?}` | `201 Created` — Joined Diagnosis JSON (รวม `patient_hn`, `patient_name`, `disease_code`, `disease_name`) | `422` (validation), `404` (`PATIENT_NOT_FOUND` / `DISEASE_NOT_FOUND`), `400` (`DIAGNOSED_BEFORE_BIRTH` / `INVALID_RECOVERY_DATE`), `409` (`DUPLICATE_DIAGNOSIS_SAME_DAY` / `ACTIVE_DIAGNOSIS_EXISTS`) |
| **FR-10** | `GET /api/v1/patient-diseases` | Query: `?patient_id=`, `?disease_id=`, `?status=`, `?include_cancelled=false` | `200 OK` — Array of Joined Diagnosis JSON | `422` |
| **FR-10** | `GET /api/v1/patient-diseases/{record_id}` | Path: `record_id: int` | `200 OK` — Joined Diagnosis JSON | `404` (`RECORD_NOT_FOUND`), `422` |
| **FR-11** | `PATCH /api/v1/patient-diseases/{record_id}` | Path: `record_id`, Body: `{severity?, status?, recovered_date?, notes?}` | `200 OK` — Updated Joined Diagnosis JSON | `404`, `422`, `400` (`INVALID_RECOVERY_DATE`), `409` (`RECORD_ALREADY_CANCELLED` / `ACTIVE_DIAGNOSIS_EXISTS`) |
| **FR-12** | `DELETE /api/v1/patient-diseases/{record_id}` | Path: `record_id: int` | `200 OK` — Cancelled Joined Diagnosis JSON (`status="cancelled"`) | `404`, `409` (`RECORD_ALREADY_CANCELLED`) |
| **NFR-01** | `GET /health` | — | `200 OK` — `{status: "ok", database: "connected"}` | `503` (DB unreachable) |

---

## 7. Non-functional Requirements (NFR)

* **NFR-01 (Containerization):** ระบบ Backend (FastAPI) และฐานข้อมูล RDBMS (PostgreSQL 16) ต้องรันแยกเป็น 2 service ภายใต้ Docker Compose (`docker compose up -d --build`) บน network เดียวกัน และมี healthcheck ยืนยันความพร้อมของฐานข้อมูลก่อน Backend เริ่มรับคำขอ
* **NFR-02 (Configuration & Secret Hygiene):** ค่าเชื่อมต่อฐานข้อมูล (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`) ต้องตั้งค่าผ่าน environment variables (`.env`) ไม่ hardcode รหัสผ่านลงในโค้ด และปิดบังค่า secret ในรายงาน
* **NFR-03 (Data Persistence via Docker Volume):** ข้อมูลฐานข้อมูลต้องจัดเก็บใน named Docker volume (`p06_pgdata:/var/lib/postgresql/data`) เมื่อสั่งหยุด (`docker compose down` โดยไม่ลบ volume) และเริ่มบริการใหม่ (`docker compose up -d`) ระเบียนที่สร้างไว้ก่อนหยุดต้องยังคงอ่านกลับมาได้ครบถ้วน
* **NFR-04 (Query Safety & Integrity):** ทุกคำสั่ง SQL ต้องส่งค่าผ่าน ORM/parameterized queries (SQLAlchemy 2.0) เพื่อป้องกัน SQL Injection และจัดการ database transaction (`commit`/`rollback`) อย่างถูกต้องไม่ให้เกิดข้อมูลค้างครึ่งทางหรือ HTTP 500 จาก constraint violation

---

## 8. Acceptance Criteria & Traceability Matrix

| Req. ID | เกณฑ์การตรวจรับ (Acceptance Criteria) | Test Case ID |
| :--- | :--- | :--- |
| FR-01 | สร้างผู้ป่วยใหม่สำเร็จ ได้ `201` และอ่านกลับพบข้อมูลในฐานข้อมูล | TC-01 |
| FR-02 | อ่านรายการผู้ป่วยทั้งหมดและรายบุคคลได้ `200` ครบถ้วนตรงฐานข้อมูล | TC-02 |
| FR-03 | แก้ไขข้อมูลผู้ป่วยสำเร็จ ได้ `200` และอ่านกลับได้ค่าใหม่ | TC-03 |
| FR-04 | ลบผู้ป่วยที่ไม่มีประวัติอ้างอิงสำเร็จ ได้ `200` และอ่านกลับได้ `404` | TC-04 |
| FR-05 | สร้างโรคใหม่สำเร็จ ได้ `201` และอ่านกลับพบข้อมูลในฐานข้อมูล | TC-05 |
| FR-06 | อ่านรายการโรคทั้งหมดและรายโรคได้ `200` ครบถ้วน | TC-06 |
| FR-07 | แก้ไขข้อมูลโรคสำเร็จ ได้ `200` และอ่านกลับได้ค่าใหม่ | TC-07 |
| FR-08 | ลบโรคที่ไม่มีประวัติอ้างอิงสำเร็จ ได้ `200` และอ่านกลับได้ `404` | TC-08 |
| FR-09 | สร้างประวัติการวินิจฉัยในตารางเชื่อมสำเร็จ ได้ `201` พร้อมข้อมูลเชื่อมโยง | TC-09 |
| FR-10 | อ่านตารางเชื่อมแสดงข้อมูลจาก `patients` (`patient_hn`, `patient_name`) และ `diseases` (`disease_code`, `disease_name`) ได้ `200` | TC-10 |
| FR-11 | แก้ไขสถานะเป็น `recovered` พร้อม `recovered_date` และหมายเหตุได้ `200` และอ่านกลับตรงตามที่แก้ | TC-11 |
| FR-12 | ยกเลิกรายการวินิจฉัยผ่าน `DELETE` ได้ `200` (`status="cancelled"`), รายการถูกซ่อนจาก list ปกติ แต่ `GET /{record_id}` ยังตรวจสอบประวัติได้ | TC-12 |
| FR-01, Data Req. | ส่งข้อมูลผิดรูปแบบ validation (เช่น `hn` ผิดรูปแบบ, `gender="X"`) ได้ `422` (`error_layer="validation"`) | TC-13 |
| FR-09 | สร้างรายการวินิจฉัยโดยอ้าง `patient_id` หรือ `disease_id` ที่ไม่มีอยู่ ได้ `404` (`error_layer="business_rule"`) | TC-14 |
| BR-01, BR-02 | บันทึกโรคเดิมให้ผู้ป่วยคนเดิมขณะยังมีเคส `active` ค้างอยู่ (หรือซ้ำวันเดียวกัน) ได้ `409` และจำนวนแถวไม่เพิ่ม | TC-15 |
| BR-04, BR-06 | ส่ง `diagnosed_date` ก่อนวันเกิดผู้ป่วย หรือส่ง `recovered_date < diagnosed_date` ได้ `400` (`error_layer="business_rule"`) | TC-16 |
| BR-03, FR-04 | พยายามลบ `Patient` ที่ยังมีประวัติใน `patient_diseases` ได้ `409` และข้อมูลผู้ป่วยยังคงอยู่ | TC-17 |
| BR-03, FR-08 | พยายามลบ `Disease` ที่ยังมีประวัติใน `patient_diseases` ได้ `409` และข้อมูลโรคยังคงอยู่ | TC-18 |
| BR-05, FR-11 | พยายามแก้ไข (`PATCH`) รายการวินิจฉัยที่ถูกยกเลิก (`cancelled`) ไปแล้ว ได้ `409` | TC-19 |
| NFR-01, NFR-03 | สถานะ Docker `backend` และ `db` ทำงานปกติ; หลัง `docker compose down` และ `up -d` ด้วย volume เดิม ข้อมูลที่สร้างไว้ยังอ่านได้ครบ `200` | TC-20 |
