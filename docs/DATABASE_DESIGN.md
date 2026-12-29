# Database Design & Normalization (1NF–3NF)
## ระบบจัดการผู้ป่วยและโรค (P06: `patients`, `diseases`, `patient_diseases`)

---

## 1. ข้อมูลดิบ (Unnormalized Form — UNF)

สมมติข้อมูลดิบจากแบบฟอร์มทะเบียนผู้ป่วยของคลินิก ซึ่งบันทึกข้อมูลผู้ป่วย 1 คนใน 1 แถว และใส่รายการโรคที่วินิจฉัยพร้อมรายละเอียดรวมอยู่ในช่องเดียวกัน (เกิดกลุ่มค่าซ้ำ / Repeating Groups) และเก็บข้อมูลที่คำนวณได้หรือข้อมูลอ้างอิงซ้ำซ้อน:

| patient_id | hn | full_name | date_of_birth | age | gender | phone | blood_type | diagnoses_list *(Repeating Group)* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | HN-0001 | สมชาย ใจดี | 1990-05-14 | 36 | M | 081-111-2222 | O | `[101, J10.1, Influenza, Respiratory, MediumRisk, false, 2026-01-10, moderate, recovered, 2026-01-17]`, `[102, E11.9, Type 2 Diabetes, Metabolic, HighRisk, true, 2026-02-01, mild, chronic, NULL]` |
| 2 | HN-0002 | สุดา รักเรียน | 1995-08-22 | 31 | F | 089-222-3333 | A | `[101, J10.1, Influenza, Respiratory, MediumRisk, false, 2026-01-12, mild, active, NULL]` |

**ความหมายของ 1 แถวหลังแตกกลุ่มค่าซ้ำ:** แทนเหตุการณ์การวินิจฉัยโรคของผู้ป่วย 1 คน ต่อ 1 โรค ใน 1 วันที่วินิจฉัย (`diagnosed_date`)

### Candidate Keys (จากกติกาธุรกิจ BR-01 และ BR-07)
* กติกา **BR-01:** ผู้ป่วยคนเดิมไม่สามารถถูกวินิจฉัยโรคเดิมซ้ำในวันเดียวกันได้
* กติกา **BR-07:** `hn` ไม่ซ้ำต่อผู้ป่วย 1 คน และ `disease_code` ไม่ซ้ำต่อโรค 1 โรค
* ดังนั้น Candidate Keys ของรีเลชันหลังแตกค่าซ้ำ คือ:
  1. `(patient_id, disease_id, diagnosed_date)` — *เลือกเป็น Composite Key หลักในขั้นวิเคราะห์*
  2. `(hn, disease_code, diagnosed_date)`

### Functional Dependencies (FDs) ที่มาจากกติกาธุรกิจ
1. `patient_id -> hn, full_name, date_of_birth, age, gender, phone, blood_type`
2. `hn -> patient_id, full_name, date_of_birth, age, gender, phone, blood_type`
3. `date_of_birth -> age` *(ค่าอายุขึ้นอยู่กับวันเกิด — Transitive / Derived Dependency)*
4. `disease_id -> disease_code, disease_name, category, category_risk_level, is_chronic, description`
5. `disease_code -> disease_id, disease_name, category, category_risk_level, is_chronic, description`
6. `category -> category_risk_level` *(ระดับความเสี่ยงของกลุ่มโรคขึ้นอยู่กับ `category` — Transitive Dependency)*
7. `(patient_id, disease_id, diagnosed_date) -> severity, status, recovered_date, notes`

---

## 2. การจัดทำ Normalization ตั้งแต่ 1NF ถึง 3NF

### ขั้นที่ 1: First Normal Form (1NF)
* **ปัญหาใน UNF:** คอลัมน์ `diagnoses_list` เก็บหลายโรคและหลายค่าไว้ในช่องเดียว (ไม่เป็น Atomic Value) ทำให้ค้นหา อัปเดต หรือบังคับเงื่อนไขระดับฟิลด์ไม่ได้
* **การปรับปรุงเป็น 1NF:** แตกกลุ่มค่าซ้ำออกให้ **1 แถวเก็บเพียง 1 เหตุการณ์การวินิจฉัย** และทุกคอลัมน์มีเพียงค่าเดียว (Atomic)

**ตารางหลังจัดเป็น 1NF (`Patient_Disease_1NF`):** *(Primary Key = `(patient_id, disease_id, diagnosed_date)`)*

| patient_id | hn | full_name | date_of_birth | age | gender | disease_id | disease_code | disease_name | category | category_risk_level | is_chronic | diagnosed_date | severity | status | recovered_date |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | HN-0001 | สมชาย ใจดี | 1990-05-14 | 36 | M | 101 | J10.1 | Influenza | Respiratory | MediumRisk | false | 2026-01-10 | moderate | recovered | 2026-01-17 |
| 1 | HN-0001 | สมชาย ใจดี | 1990-05-14 | 36 | M | 102 | E11.9 | Type 2 Diabetes | Metabolic | HighRisk | true | 2026-02-01 | mild | chronic | NULL |
| 2 | HN-0002 | สุดา รักเรียน | 1995-08-22 | 31 | F | 101 | J10.1 | Influenza | Respiratory | MediumRisk | false | 2026-01-12 | mild | active | NULL |

---

### ขั้นที่ 2: Second Normal Form (2NF)
* **การตรวจ Partial Dependency:** ตาราง 1NF มีคีย์ผสม `(patient_id, disease_id, diagnosed_date)` และพบการขึ้นต่อเพียงบางส่วนของคีย์หลักดังนี้:
  * **Partial Dependency ชุดที่ 1:** `hn, full_name, date_of_birth, age, gender, phone, blood_type` ขึ้นอยู่กับ `patient_id` เพียงส่วนเดียว (ทำให้ข้อมูลผู้ป่วยซ้ำทุกครั้งที่ตรวจพบโรคใหม่)
  * **Partial Dependency ชุดที่ 2:** `disease_code, disease_name, category, category_risk_level, is_chronic, description` ขึ้นอยู่กับ `disease_id` เพียงส่วนเดียว (ทำให้ข้อมูลโรคซ้ำทุกครั้งที่มีผู้ป่วยรายใหม่เป็นโรคเดียวกัน)
  * **Full Functional Dependency:** `severity, status, recovered_date, notes` ขึ้นอยู่กับคีย์เต็ม `(patient_id, disease_id, diagnosed_date)`
* **การปรับปรุงเป็น 2NF:** แยกตารางออกเป็น 3 ตาราง ได้แก่:
  1. `patients(patient_id [PK], hn, full_name, date_of_birth, age, gender, phone, blood_type, created_at)`
  2. `diseases(disease_id [PK], disease_code, disease_name, category, category_risk_level, is_chronic, description, created_at)`
  3. `patient_diseases(record_id [PK], patient_id [FK], disease_id [FK], diagnosed_date, severity, status, recovered_date, notes, created_at, updated_at)` โดยมี `UNIQUE(patient_id, disease_id, diagnosed_date)` คงบทบาท Candidate Key จากกติกา BR-01 และใช้ `record_id` เป็น Surrogate PK เพื่อให้อ้างอิงผ่าน REST API (`/patient-diseases/{record_id}`) ได้สะดวกและปลอดภัย

---

### ขั้นที่ 3: Third Normal Form (3NF)
* **การตรวจ Transitive Dependency ในแต่ละตารางที่ได้จาก 2NF:**
  1. **ตาราง `patients`:** พบ `patient_id -> date_of_birth -> age` โดย `age` เป็นแอตทริบิวต์ที่คำนวณได้จาก `date_of_birth` และเปลี่ยนแปลงทุกปี หากเก็บไว้จะเกิดความไม่สอดคล้อง -> **ตัดคอลัมน์ `age` ออก** (คำนวณจาก `date_of_birth` เมื่อต้องการใช้งาน) หลังตัดออกแล้ว ทุก non-key attribute (`full_name`, `date_of_birth`, `gender`, `phone`, `blood_type`, `created_at`) ขึ้นตรงต่อคีย์หลัก `patient_id` (และ Alternate Key `hn`) เท่านั้น
  2. **ตาราง `diseases`:** พบ `disease_id -> category -> category_risk_level` โดย `category_risk_level` ขึ้นอยู่กับ `category` ซึ่งเป็น non-key attribute -> **ตัด `category_risk_level` ออก** เพราะไม่ได้อยู่ในขอบเขตข้อมูลหลักของโรค (และความรุนแรงจริงของแต่ละผู้ป่วยถูกเก็บแยกตามเหตุการณ์ใน `patient_diseases.severity` อยู่แล้ว) หลังตัดออกแล้ว ทุก non-key attribute (`disease_name`, `category`, `is_chronic`, `description`, `created_at`) ขึ้นตรงต่อ `disease_id` (และ Alternate Key `disease_code`) เท่านั้น
  3. **ตาราง `patient_diseases`:** ตรวจสอบแล้ว **ไม่พบ Transitive Dependency** เพราะ `severity`, `status`, `recovered_date`, `notes`, `created_at`, `updated_at` ล้วนเป็นคุณสมบัติเฉพาะของเหตุการณ์การวินิจฉัยนั้นๆ และขึ้นตรงต่อ `record_id` (และ candidate key `(patient_id, disease_id, diagnosed_date)`) เท่านั้น

**สรุปผล 3NF — ได้ 3 ตารางที่ปราศจาก Repeating Group, Partial Dependency และ Transitive Dependency:**
* `patients(patient_id, hn, full_name, date_of_birth, gender, phone, blood_type, created_at)`
* `diseases(disease_id, disease_code, disease_name, category, is_chronic, description, created_at)`
* `patient_diseases(record_id, patient_id, disease_id, diagnosed_date, severity, status, recovered_date, notes, created_at, updated_at)`

---

## 3. ER Diagram (Crow's Foot Notation)

```mermaid
erDiagram
    PATIENTS {
        int patient_id PK
        varchar(12) hn UK
        varchar(120) full_name
        date date_of_birth
        char(1) gender
        varchar(20) phone
        varchar(3) blood_type
        timestamptz created_at
    }

    DISEASES {
        int disease_id PK
        varchar(16) disease_code UK
        varchar(150) disease_name
        varchar(60) category
        boolean is_chronic
        text description
        timestamptz created_at
    }

    PATIENT_DISEASES {
        int record_id PK
        int patient_id FK
        int disease_id FK
        date diagnosed_date "UQ(patient_id,disease_id,diagnosed_date)"
        varchar(10) severity
        varchar(12) status
        date recovered_date
        text notes
        timestamptz created_at
        timestamptz updated_at
    }

    PATIENTS ||--o{ PATIENT_DISEASES : "has diagnosis (1,1 to 0,N)"
    DISEASES ||--o{ PATIENT_DISEASES : "is diagnosed in (1,1 to 0,N)"
```

### คำอธิบาย Cardinality, Optionality และเหตุผลของแอตทริบิวต์ในตารางเชื่อม
* **`PATIENTS (1,1) — (0,N) PATIENT_DISEASES`:**
  * ผู้ป่วย 1 คน อาจมีประวัติการวินิจฉัย **0 หรือหลายครั้ง** (`0..N` — Optional เพราะผู้ป่วยที่เพิ่งลงทะเบียนใหม่ยังอาจไม่มีประวัติโรค)
  * ประวัติการวินิจฉัย 1 รายการ ต้องระบุผู้ป่วย **เพียง 1 คนเท่านั้น** (`1..1` — Mandatory, `patient_id NOT NULL`)
* **`DISEASES (1,1) — (0,N) PATIENT_DISEASES`:**
  * โรค 1 โรค อาจถูกวินิจฉัยในผู้ป่วย **0 หรือหลายครั้ง** (`0..N` — Optional เพราะโรคในฐานข้อมูลอ้างอิงอาจยังไม่เคยมีผู้ป่วยเป็น)
  * ประวัติการวินิจฉัย 1 รายการ ต้องอ้างถึงโรค **เพียง 1 โรคเท่านั้น** (`1..1` — Mandatory, `disease_id NOT NULL`)
* **เหตุใดข้อมูลเฉพาะเหตุการณ์จึงอยู่ในตารางเชื่อม (`patient_diseases`):**
  * `diagnosed_date`, `severity`, `status`, `recovered_date`, และ `notes` **ไม่ใช่คุณสมบัติถาวรของผู้ป่วย** และ **ไม่ใช่คุณสมบัติคงที่ของโรค** เช่น โรคไข้หวัดใหญ่ (`J10.1`) อาจเกิดกับนายสมชายด้วยความรุนแรง `moderate` และหายแล้ว (`recovered`) แต่เกิดกับนางสาวสุดาด้วยความรุนแรง `mild` และยังรักษาอยู่ (`active`) อีกทั้งผู้ป่วยคนเดิมอาจป่วยโรคเดิมอีกครั้งในคนละวันด้วยความรุนแรงต่างกัน ข้อมูลเหล่านี้จึงต้องอยู่บนตารางเชื่อม `patient_diseases` เท่านั้น

---

## 4. Data Dictionary

| ตาราง / ฟิลด์ | ชนิด / ขนาด | คีย์ / อ้างถึง | NULL / Default / Constraint | ความหมาย / ตัวอย่าง |
| :--- | :--- | :--- | :--- | :--- |
| **`patients.patient_id`** | `SERIAL` (`INTEGER`) | **PK** | `NOT NULL`, Auto-increment | รหัสอ้างอิงผู้ป่วยภายในระบบ เช่น `1` |
| **`patients.hn`** | `VARCHAR(12)` | **UNIQUE** (AK) | `NOT NULL`, `UNIQUE`, `CHECK (hn ~ '^HN-[0-9]{4,8}$')` | รหัสเวชระเบียนผู้ป่วย เช่น `HN-0001` |
| **`patients.full_name`** | `VARCHAR(120)` | — | `NOT NULL`, `CHECK (char_length(trim(full_name)) >= 2)` | ชื่อ-นามสกุลผู้ป่วย เช่น `สมชาย ใจดี` |
| **`patients.date_of_birth`** | `DATE` | — | `NOT NULL`, `CHECK (date_of_birth BETWEEN '1900-01-01' AND CURRENT_DATE)` | วันเดือนปีเกิด เช่น `1990-05-14` |
| **`patients.gender`** | `CHAR(1)` | — | `NOT NULL`, `CHECK (gender IN ('M','F','O'))` | เพศ (`M`=ชาย, `F`=หญิง, `O`=อื่นๆ) เช่น `M` |
| **`patients.phone`** | `VARCHAR(20)` | — | `NULL` (ยังไม่แจ้งเบอร์) | เบอร์โทรศัพท์ติดต่อ เช่น `081-111-2222` |
| **`patients.blood_type`** | `VARCHAR(3)` | — | `NULL`, `CHECK (blood_type IS NULL OR blood_type IN ('A','B','AB','O'))` | หมู่เลือด เช่น `O` หรือ `NULL` |
| **`patients.created_at`** | `TIMESTAMPTZ` | — | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | วันเวลาที่ลงทะเบียนผู้ป่วย |
| **`diseases.disease_id`** | `SERIAL` (`INTEGER`) | **PK** | `NOT NULL`, Auto-increment | รหัสอ้างอิงโรคภายในระบบ เช่น `1` |
| **`diseases.disease_code`** | `VARCHAR(16)` | **UNIQUE** (AK) | `NOT NULL`, `UNIQUE`, `CHECK (disease_code ~ '^[A-Z][0-9]{2}(\.[0-9A-Z]{1,4})?$')` | รหัสโรคมาตรฐานแนว ICD-10 เช่น `J10.1` |
| **`diseases.disease_name`** | `VARCHAR(150)` | — | `NOT NULL`, `CHECK (char_length(trim(disease_name)) >= 2)` | ชื่อโรค เช่น `Influenza` |
| **`diseases.category`** | `VARCHAR(60)` | — | `NOT NULL`, `CHECK (category IN ('Infectious','Chronic','Respiratory','Cardiovascular','Metabolic','Other'))` | กลุ่มโรค เช่น `Respiratory` |
| **`diseases.is_chronic`** | `BOOLEAN` | — | `NOT NULL`, `DEFAULT FALSE` | ระบุว่าเป็นโรคเรื้อรังหรือไม่ เช่น `false` |
| **`diseases.description`** | `TEXT` | — | `NULL` (ไม่มีคำอธิบายเพิ่ม) | คำอธิบายอาการและลักษณะโรค |
| **`diseases.created_at`** | `TIMESTAMPTZ` | — | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | วันเวลาที่สร้างข้อมูลโรค |
| **`patient_diseases.record_id`** | `SERIAL` (`INTEGER`) | **PK** | `NOT NULL`, Auto-increment | รหัสอ้างอิงเหตุการณ์วินิจฉัย เช่น `1` |
| **`patient_diseases.patient_id`** | `INTEGER` | **FK** -> `patients(patient_id)` | `NOT NULL`, `ON UPDATE CASCADE ON DELETE RESTRICT`, ร่วมใน `UQ(patient_id, disease_id, diagnosed_date)` | รหัสผู้ป่วยที่รับการวินิจฉัย เช่น `1` |
| **`patient_diseases.disease_id`** | `INTEGER` | **FK** -> `diseases(disease_id)` | `NOT NULL`, `ON UPDATE CASCADE ON DELETE RESTRICT`, ร่วมใน `UQ(patient_id, disease_id, diagnosed_date)` | รหัสโรคที่ตรวจพบ เช่น `1` |
| **`patient_diseases.diagnosed_date`** | `DATE` | ร่วมใน **UNIQUE** | `NOT NULL`, `CHECK (diagnosed_date <= CURRENT_DATE)` | วันที่แพทย์วินิจฉัย เช่น `2026-01-10` |
| **`patient_diseases.severity`** | `VARCHAR(10)` | — | `NOT NULL`, `CHECK (severity IN ('mild','moderate','severe','critical'))` | ระดับความรุนแรง เช่น `moderate` |
| **`patient_diseases.status`** | `VARCHAR(12)` | ร่วมใน Partial Unique Index | `NOT NULL`, `DEFAULT 'active'`, `CHECK (status IN ('active','recovered','chronic','cancelled'))` | สถานะการรักษา (`active` ซ้อนไม่ได้ต่อคู่ patient+disease) |
| **`patient_diseases.recovered_date`** | `DATE` | — | `NULL`, `CHECK (recovered_date IS NULL OR recovered_date >= diagnosed_date)` และสอดคล้อง `status` (BR-06) | วันที่รักษาหาย เช่น `2026-01-17` หรือ `NULL` |
| **`patient_diseases.notes`** | `TEXT` | — | `NULL` (ไม่มีบันทึกเพิ่ม) | หมายเหตุแพทย์ เช่น `รับยาต้านไวรัส 5 วัน` |
| **`patient_diseases.created_at`** | `TIMESTAMPTZ` | — | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | วันเวลาที่สร้างระเบียนการวินิจฉัย |
| **`patient_diseases.updated_at`** | `TIMESTAMPTZ` | — | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | วันเวลาที่แก้ไขระเบียนล่าสุด |

---

## 5. Database Schema (PostgreSQL DDL & Referential Behavior)

DDL จริงอยู่ที่ไฟล์ `db/init.sql` โดยกำหนดพฤติกรรมเมื่อลบหรือเปลี่ยนแปลงข้อมูลที่ถูกอ้างถึงดังนี้:
* **`ON DELETE RESTRICT`** บน FK ทั้ง `patient_id` และ `disease_id`: ป้องกันการลบข้อมูลผู้ป่วยหรือโรคที่ยังมีประวัติการรักษาอ้างอิงอยู่ (BR-03)
* **`ON UPDATE CASCADE`** บน FK ทั้ง `patient_id` และ `disease_id`: หากมีการปรับปรุงค่า PK ในตารางหลักให้ถ่ายทอดไปยังตารางเชื่อมโดยอัตโนมัติ (ไม่ทำให้ FK ขาด)
* **`UNIQUE (patient_id, disease_id, diagnosed_date)`**: ป้องกันการลงวินิจฉัยคู่เดิมซ้ำวันเดียวกัน (BR-01)
* **Partial Unique Index `uq_active_patient_disease`**: `ON patient_diseases (patient_id, disease_id) WHERE status = 'active'` ป้องกันผู้ป่วยคนเดิมมีเคสโรคเดิมที่กำลังรักษาอยู่ซ้อนกัน (BR-02)
* **`CHECK` Constraints**: คุมช่วงวันเกิด, รูปแบบ `hn` และ `disease_code`, ค่า enum ของ `gender`, `blood_type`, `category`, `severity`, `status`, และความสอดคล้องระหว่าง `status = 'recovered'` กับ `recovered_date` (BR-06)
