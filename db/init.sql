-- ============================================================================
-- IIT67-272 Worksheet 3 — Topic 6 (P06): Patient & Disease Management System
-- PostgreSQL 16 Database Schema (3NF) + Initial Seed Data
-- ============================================================================

-- 1. Main Table 1: patients
CREATE TABLE IF NOT EXISTS patients (
    patient_id    SERIAL PRIMARY KEY,
    hn            VARCHAR(12)  NOT NULL,
    full_name     VARCHAR(120) NOT NULL,
    date_of_birth DATE         NOT NULL,
    gender        CHAR(1)      NOT NULL,
    phone         VARCHAR(20)  NULL,
    blood_type    VARCHAR(3)   NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_patients_hn UNIQUE (hn),
    CONSTRAINT ck_patients_hn_format CHECK (hn ~ '^HN-[0-9]{4,8}$'),
    CONSTRAINT ck_patients_full_name CHECK (char_length(trim(full_name)) >= 2),
    CONSTRAINT ck_patients_dob CHECK (date_of_birth >= DATE '1900-01-01' AND date_of_birth <= CURRENT_DATE),
    CONSTRAINT ck_patients_gender CHECK (gender IN ('M', 'F', 'O')),
    CONSTRAINT ck_patients_blood_type CHECK (blood_type IS NULL OR blood_type IN ('A', 'B', 'AB', 'O'))
);

-- 2. Main Table 2: diseases
CREATE TABLE IF NOT EXISTS diseases (
    disease_id    SERIAL PRIMARY KEY,
    disease_code  VARCHAR(16)  NOT NULL,
    disease_name  VARCHAR(150) NOT NULL,
    category      VARCHAR(60)  NOT NULL,
    is_chronic    BOOLEAN      NOT NULL DEFAULT FALSE,
    description   TEXT         NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_diseases_code UNIQUE (disease_code),
    CONSTRAINT ck_diseases_code_format CHECK (disease_code ~ '^[A-Z][0-9]{2}(\.[0-9A-Z]{1,4})?$'),
    CONSTRAINT ck_diseases_name CHECK (char_length(trim(disease_name)) >= 2),
    CONSTRAINT ck_diseases_category CHECK (
        category IN ('Infectious', 'Chronic', 'Respiratory', 'Cardiovascular', 'Metabolic', 'Other')
    )
);

-- 3. Join Table (M:N): patient_diseases
CREATE TABLE IF NOT EXISTS patient_diseases (
    record_id      SERIAL PRIMARY KEY,
    patient_id     INTEGER     NOT NULL,
    disease_id     INTEGER     NOT NULL,
    diagnosed_date DATE        NOT NULL,
    severity       VARCHAR(10) NOT NULL,
    status         VARCHAR(12) NOT NULL DEFAULT 'active',
    recovered_date DATE        NULL,
    notes          TEXT        NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_patient_diseases_patient
        FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT fk_patient_diseases_disease
        FOREIGN KEY (disease_id) REFERENCES diseases (disease_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    -- BR-01: Same patient cannot be diagnosed with the same disease twice on the same day
    CONSTRAINT uq_patient_disease_date UNIQUE (patient_id, disease_id, diagnosed_date),

    CONSTRAINT ck_pd_diagnosed_date CHECK (diagnosed_date <= CURRENT_DATE),
    CONSTRAINT ck_pd_severity CHECK (severity IN ('mild', 'moderate', 'severe', 'critical')),
    CONSTRAINT ck_pd_status CHECK (status IN ('active', 'recovered', 'chronic', 'cancelled')),
    CONSTRAINT ck_pd_recovered_after_diagnosed CHECK (
        recovered_date IS NULL OR recovered_date >= diagnosed_date
    ),
    -- BR-06: recovered_date is required iff status = 'recovered'
    CONSTRAINT ck_pd_recovered_date_status CHECK (
        (status = 'recovered' AND recovered_date IS NOT NULL)
        OR (status <> 'recovered' AND recovered_date IS NULL)
    )
);

-- BR-02: Partial Unique Index — only 1 active episode per (patient_id, disease_id) at a time
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_patient_disease
    ON patient_diseases (patient_id, disease_id)
    WHERE status = 'active';

-- Supporting lookup indexes on Foreign Keys
CREATE INDEX IF NOT EXISTS idx_patient_diseases_patient_id ON patient_diseases (patient_id);
CREATE INDEX IF NOT EXISTS idx_patient_diseases_disease_id ON patient_diseases (disease_id);

-- ============================================================================
-- Seed Data (Sufficient baseline records for testing & demonstration)
-- ============================================================================
INSERT INTO patients (hn, full_name, date_of_birth, gender, phone, blood_type)
VALUES
    ('HN-0001', 'สมชาย ใจดี',   '1990-05-14', 'M', '081-111-2222', 'O'),
    ('HN-0002', 'สุดา รักเรียน', '1995-08-22', 'F', '089-222-3333', 'A'),
    ('HN-0003', 'วิชัย มั่นคง',  '1982-11-03', 'M', NULL,           'B')
ON CONFLICT (hn) DO NOTHING;

INSERT INTO diseases (disease_code, disease_name, category, is_chronic, description)
VALUES
    ('J10.1', 'Influenza',              'Respiratory',    FALSE, 'ไข้หวัดใหญ่ตามฤดูกาล มีไข้สูง ปวดเมื่อยและไอ'),
    ('E11.9', 'Type 2 Diabetes',        'Metabolic',      TRUE,  'โรคเบาหวานชนิดที่ 2 ต้องติดตามระดับน้ำตาลต่อเนื่อง'),
    ('I10',   'Essential Hypertension', 'Cardiovascular', TRUE,  'ภาวะความดันโลหิตสูงปฐมภูมิ')
ON CONFLICT (disease_code) DO NOTHING;

INSERT INTO patient_diseases (patient_id, disease_id, diagnosed_date, severity, status, recovered_date, notes)
VALUES
    (1, 1, '2026-01-10', 'moderate', 'recovered', '2026-01-17', 'รับยาต้านไวรัส 5 วัน อาการดีขึ้นตามลำดับ'),
    (1, 2, '2026-02-01', 'mild',     'chronic',   NULL,         'ควบคุมอาหารและติดตามค่าน้ำตาลทุก 3 เดือน'),
    (2, 1, '2026-03-05', 'mild',     'active',    NULL,         'พักผ่อนและรับยาลดไข้ตามอาการ')
ON CONFLICT (patient_id, disease_id, diagnosed_date) DO NOTHING;
