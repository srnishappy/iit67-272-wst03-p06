"""Generate a crisp, publication-grade Crow's Foot ER Diagram (SVG) for Topic 6 (P06)."""

from pathlib import Path

SVG_CONTENT = """<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="620" viewBox="0 0 1280 620">
  <defs>
    <style>
      .bg { fill: #f8fafc; }
      .title { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 22px; font-weight: 700; fill: #0f172a; }
      .subtitle { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 13px; fill: #475569; }
      .card { fill: #ffffff; stroke: #1e293b; stroke-width: 2; rx: 10; ry: 10; filter: url(#shadow); }
      .hdr-main { fill: #1d4ed8; }
      .hdr-join { fill: #0f766e; }
      .hdr-text { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 16px; font-weight: 700; fill: #ffffff; }
      .hdr-sub { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 11px; fill: #dbeafe; }
      .hdr-sub-join { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 11px; fill: #ccfbf1; }
      .col-name { font-family: Consolas, 'Courier New', monospace; font-size: 13px; fill: #0f172a; }
      .col-pk { font-family: Consolas, 'Courier New', monospace; font-size: 13px; font-weight: 700; fill: #0f172a; }
      .col-type { font-family: Consolas, 'Courier New', monospace; font-size: 12px; fill: #475569; }
      .badge-pk { fill: #fef3c7; stroke: #d97706; stroke-width: 1; rx: 4; }
      .badge-fk { fill: #dbeafe; stroke: #2563eb; stroke-width: 1; rx: 4; }
      .badge-uk { fill: #ede9fe; stroke: #7c3aed; stroke-width: 1; rx: 4; }
      .badge-txt-pk { font-family: 'Segoe UI', sans-serif; font-size: 10px; font-weight: 700; fill: #92400e; }
      .badge-txt-fk { font-family: 'Segoe UI', sans-serif; font-size: 10px; font-weight: 700; fill: #1e40af; }
      .badge-txt-uk { font-family: 'Segoe UI', sans-serif; font-size: 10px; font-weight: 700; fill: #5b21b6; }
      .rel-line { stroke: #334155; stroke-width: 2.4; fill: none; }
      .rel-label { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 12px; font-weight: 600; fill: #1e293b; }
      .rel-card { font-family: Consolas, monospace; font-size: 12px; font-weight: 700; fill: #0f766e; }
      .note-box { fill: #f1f5f9; stroke: #94a3b8; stroke-width: 1.2; rx: 8; }
      .note-txt { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 12px; fill: #334155; }
      .sep { stroke: #e2e8f0; stroke-width: 1; }
    </style>
    <filter id="shadow" x="-5%" y="-5%" width="112%" height="112%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0f172a" flood-opacity="0.10"/>
    </filter>
  </defs>

  <rect class="bg" x="0" y="0" width="1280" height="620"/>

  <!-- Title -->
  <text class="title" x="40" y="42">ER Diagram (3NF) — ระบบจัดการผู้ป่วยและโรค (P06: Patients, Diseases, Patient_Diseases)</text>
  <text class="subtitle" x="40" y="64">Crow's Foot Notation | แสดงคีย์หลัก (PK), คีย์นอก (FK), คีย์คู่แข่ง (UK), Cardinality และ Optionality ทั้งสองด้าน</text>

  <!-- ==================== ENTITY 1: PATIENTS ==================== -->
  <g transform="translate(40, 100)">
    <rect class="card" x="0" y="0" width="320" height="312"/>
    <path d="M 10 0 H 310 Q 320 0 320 10 V 52 H 0 V 10 Q 0 0 10 0 Z" class="hdr-main"/>
    <text class="hdr-text" x="16" y="25">patients</text>
    <text class="hdr-sub" x="16" y="42">ตารางหลักที่ 1 — ข้อมูลผู้ป่วย</text>

    <!-- Rows -->
    <rect class="badge-pk" x="12" y="64" width="28" height="18"/><text class="badge-txt-pk" x="19" y="77">PK</text>
    <text class="col-pk" x="48" y="77">patient_id</text>
    <text class="col-type" x="198" y="77">SERIAL</text>
    <line class="sep" x1="12" y1="90" x2="308" y2="90"/>

    <rect class="badge-uk" x="12" y="98" width="28" height="18"/><text class="badge-txt-uk" x="19" y="111">UK</text>
    <text class="col-name" x="48" y="111">hn</text>
    <text class="col-type" x="198" y="111">VARCHAR(12) NN</text>

    <text class="col-name" x="48" y="140">full_name</text>
    <text class="col-type" x="198" y="140">VARCHAR(120) NN</text>

    <text class="col-name" x="48" y="169">date_of_birth</text>
    <text class="col-type" x="198" y="169">DATE NN</text>

    <text class="col-name" x="48" y="198">gender</text>
    <text class="col-type" x="198" y="198">CHAR(1) NN</text>

    <text class="col-name" x="48" y="227">phone</text>
    <text class="col-type" x="198" y="227">VARCHAR(20) NULL</text>

    <text class="col-name" x="48" y="256">blood_type</text>
    <text class="col-type" x="198" y="256">VARCHAR(3) NULL</text>

    <text class="col-name" x="48" y="285">created_at</text>
    <text class="col-type" x="198" y="285">TIMESTAMPTZ NN</text>
  </g>

  <!-- ==================== JOIN ENTITY: PATIENT_DISEASES ==================== -->
  <g transform="translate(460, 88)">
    <rect class="card" x="0" y="0" width="360" height="398"/>
    <path d="M 10 0 H 350 Q 360 0 360 10 V 52 H 0 V 10 Q 0 0 10 0 Z" class="hdr-join"/>
    <text class="hdr-text" x="16" y="25">patient_diseases</text>
    <text class="hdr-sub-join" x="16" y="42">ตารางเชื่อม (M:N) — ประวัติการวินิจฉัยโรคของผู้ป่วย</text>

    <rect class="badge-pk" x="12" y="64" width="28" height="18"/><text class="badge-txt-pk" x="19" y="77">PK</text>
    <text class="col-pk" x="48" y="77">record_id</text>
    <text class="col-type" x="218" y="77">SERIAL</text>
    <line class="sep" x1="12" y1="90" x2="348" y2="90"/>

    <rect class="badge-fk" x="12" y="98" width="28" height="18"/><text class="badge-txt-fk" x="19" y="111">FK</text>
    <text class="col-name" x="48" y="111">patient_id</text>
    <text class="col-type" x="218" y="111">INTEGER NN (UQ*)</text>

    <rect class="badge-fk" x="12" y="127" width="28" height="18"/><text class="badge-txt-fk" x="19" y="140">FK</text>
    <text class="col-name" x="48" y="140">disease_id</text>
    <text class="col-type" x="218" y="140">INTEGER NN (UQ*)</text>

    <rect class="badge-uk" x="12" y="156" width="28" height="18"/><text class="badge-txt-uk" x="17" y="169">UQ*</text>
    <text class="col-name" x="48" y="169">diagnosed_date</text>
    <text class="col-type" x="218" y="169">DATE NN</text>
    <line class="sep" x1="12" y1="183" x2="348" y2="183"/>

    <text class="col-name" x="48" y="204">severity</text>
    <text class="col-type" x="218" y="204">VARCHAR(10) NN</text>

    <text class="col-name" x="48" y="233">status</text>
    <text class="col-type" x="218" y="233">VARCHAR(12) NN</text>

    <text class="col-name" x="48" y="262">recovered_date</text>
    <text class="col-type" x="218" y="262">DATE NULL</text>

    <text class="col-name" x="48" y="291">notes</text>
    <text class="col-type" x="218" y="291">TEXT NULL</text>

    <text class="col-name" x="48" y="320">created_at</text>
    <text class="col-type" x="218" y="320">TIMESTAMPTZ NN</text>

    <text class="col-name" x="48" y="349">updated_at</text>
    <text class="col-type" x="218" y="349">TIMESTAMPTZ NN</text>

    <text class="subtitle" x="14" y="382">*UQ = UNIQUE(patient_id, disease_id, diagnosed_date) &amp; Partial UQ(active)</text>
  </g>

  <!-- ==================== ENTITY 2: DISEASES ==================== -->
  <g transform="translate(920, 100)">
    <rect class="card" x="0" y="0" width="320" height="284"/>
    <path d="M 10 0 H 310 Q 320 0 320 10 V 52 H 0 V 10 Q 0 0 10 0 Z" class="hdr-main"/>
    <text class="hdr-text" x="16" y="25">diseases</text>
    <text class="hdr-sub" x="16" y="42">ตารางหลักที่ 2 — ข้อมูลโรค</text>

    <rect class="badge-pk" x="12" y="64" width="28" height="18"/><text class="badge-txt-pk" x="19" y="77">PK</text>
    <text class="col-pk" x="48" y="77">disease_id</text>
    <text class="col-type" x="192" y="77">SERIAL</text>
    <line class="sep" x1="12" y1="90" x2="308" y2="90"/>

    <rect class="badge-uk" x="12" y="98" width="28" height="18"/><text class="badge-txt-uk" x="19" y="111">UK</text>
    <text class="col-name" x="48" y="111">disease_code</text>
    <text class="col-type" x="192" y="111">VARCHAR(16) NN</text>

    <text class="col-name" x="48" y="140">disease_name</text>
    <text class="col-type" x="192" y="140">VARCHAR(150) NN</text>

    <text class="col-name" x="48" y="169">category</text>
    <text class="col-type" x="192" y="169">VARCHAR(60) NN</text>

    <text class="col-name" x="48" y="198">is_chronic</text>
    <text class="col-type" x="192" y="198">BOOLEAN NN</text>

    <text class="col-name" x="48" y="227">description</text>
    <text class="col-type" x="192" y="227">TEXT NULL</text>

    <text class="col-name" x="48" y="256">created_at</text>
    <text class="col-type" x="192" y="256">TIMESTAMPTZ NN</text>
  </g>

  <!-- ==================== RELATIONSHIP 1: PATIENTS (1,1) -- (0,N) PATIENT_DISEASES ==================== -->
  <line class="rel-line" x1="360" y1="196" x2="460" y2="196"/>
  <!-- Mandatory One (||) on Patients side -->
  <line class="rel-line" x1="372" y1="184" x2="372" y2="208"/>
  <line class="rel-line" x1="380" y1="184" x2="380" y2="208"/>
  <!-- Optional Many (o<) on Patient_Diseases side -->
  <circle cx="436" cy="196" r="6" fill="#f8fafc" stroke="#334155" stroke-width="2.2"/>
  <line class="rel-line" x1="444" y1="196" x2="460" y2="184"/>
  <line class="rel-line" x1="444" y1="196" x2="460" y2="208"/>
  <text class="rel-card" x="366" y="176">1..1</text>
  <text class="rel-card" x="425" y="176">0..N</text>
  <text class="rel-label" x="372" y="226">has diagnosis</text>
  <text class="subtitle" x="366" y="244">ON DELETE</text>
  <text class="subtitle" x="372" y="259">RESTRICT</text>

  <!-- ==================== RELATIONSHIP 2: PATIENT_DISEASES (0,N) -- (1,1) DISEASES ==================== -->
  <line class="rel-line" x1="820" y1="225" x2="920" y2="225"/>
  <!-- Optional Many (>o) on Patient_Diseases side -->
  <line class="rel-line" x1="836" y1="225" x2="820" y2="213"/>
  <line class="rel-line" x1="836" y1="225" x2="820" y2="237"/>
  <circle cx="844" cy="225" r="6" fill="#f8fafc" stroke="#334155" stroke-width="2.2"/>
  <!-- Mandatory One (||) on Diseases side -->
  <line class="rel-line" x1="900" y1="213" x2="900" y2="237"/>
  <line class="rel-line" x1="908" y1="213" x2="908" y2="237"/>
  <text class="rel-card" x="826" y="205">0..N</text>
  <text class="rel-card" x="886" y="205">1..1</text>
  <text class="rel-label" x="828" y="255">diagnosed in</text>
  <text class="subtitle" x="836" y="273">ON DELETE</text>
  <text class="subtitle" x="842" y="288">RESTRICT</text>

  <!-- ==================== EXPLANATION NOTE BOX ==================== -->
  <rect class="note-box" x="40" y="512" width="1200" height="84"/>
  <text class="note-txt" x="58" y="538" font-weight="700">สรุปเหตุผลการออกแบบความสัมพันธ์ (M:N ผ่านตารางเชื่อม patient_diseases):</text>
  <text class="note-txt" x="58" y="560">• ผู้ป่วย 1 คนเป็นได้หลายโรค (0..N) และ 1 โรคเกิดกับผู้ป่วยได้หลายคน (0..N) โดยแต่ละประวัติการวินิจฉัยต้องอ้างถึงผู้ป่วย 1 คน (1..1) และโรค 1 โรค (1..1)</text>
  <text class="note-txt" x="58" y="582">• ฟิลด์เฉพาะเหตุการณ์ (diagnosed_date, severity, status, recovered_date, notes) จึงต้องอยู่ใน patient_diseases และบังคับ ON DELETE RESTRICT เพื่อรักษาประวัติเวชระเบียน (BR-03)</text>
</svg>
"""

out_path = Path(__file__).resolve().parent.parent / "evidence" / "er_diagram.svg"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(SVG_CONTENT.strip() + "\n", encoding="utf-8")
print(f"Generated ER diagram SVG at: {out_path}")
