"""
Automated API Verification Script for IIT67-272 Worksheet 3 (Topic 6 / P06)
Executes TC-01 through TC-20 against http://localhost:8000 using Python stdlib only.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = "http://localhost:8000"


def api_call(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
    url = f"{BASE_URL}{path}"
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8")
        try:
            parsed = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            parsed = raw
        return err.code, parsed


def record_case(
    results: list[dict[str, Any]],
    tc_id: str,
    req_id: str,
    title: str,
    method: str,
    path: str,
    request_body: Any,
    expected_status: int,
    actual_status: int,
    response_body: Any,
    passed: bool,
    verification: dict[str, Any] | None = None,
) -> None:
    entry = {
        "tc_id": tc_id,
        "req_id": req_id,
        "title": title,
        "method": method,
        "url": f"{BASE_URL}{path}",
        "request_body": request_body,
        "expected_status": expected_status,
        "actual_status": actual_status,
        "response_body": response_body,
        "verification": verification,
        "status": "Pass" if passed else "Fail",
    }
    results.append(entry)
    mark = "PASS" if passed else "FAIL"
    print(f"[{mark}] {tc_id} ({req_id}) {method} {path} -> HTTP {actual_status} (expected {expected_status})")


def run_suite() -> int:
    results: list[dict[str, Any]] = []

    # Health check first
    st, body = api_call("GET", "/health")
    if st != 200 or not isinstance(body, dict) or body.get("database") != "connected":
        print(f"Health check failed: HTTP {st} {body}")
        return 1

    # ------------------------------------------------------------------
    # CRUD 1: Patients (TC-01 .. TC-04)
    # ------------------------------------------------------------------
    p_create_body = {
        "hn": "HN-0101",
        "full_name": "กิตติพงษ์ แสงทอง",
        "date_of_birth": "1998-07-15",
        "gender": "M",
        "phone": "082-333-4444",
        "blood_type": "B",
    }
    st, p_created = api_call("POST", "/api/v1/patients", p_create_body)
    created_pid = p_created.get("patient_id") if isinstance(p_created, dict) else None
    v_st, v_body = api_call("GET", f"/api/v1/patients/{created_pid}") if created_pid else (0, None)
    record_case(
        results, "TC-01", "FR-01", "Create Patient (สำเร็จ)",
        "POST", "/api/v1/patients", p_create_body, 201, st, p_created,
        passed=(st == 201 and created_pid is not None and v_st == 200 and v_body.get("hn") == "HN-0101"),
        verification={"method": "GET", "path": f"/api/v1/patients/{created_pid}", "status": v_st, "body": v_body},
    )

    st, p_list = api_call("GET", "/api/v1/patients?search=HN-0101")
    record_case(
        results, "TC-02", "FR-02", "Read Patient List / Search (สำเร็จ)",
        "GET", "/api/v1/patients?search=HN-0101", None, 200, st, p_list,
        passed=(st == 200 and isinstance(p_list, list) and len(p_list) == 1 and p_list[0]["hn"] == "HN-0101"),
    )

    p_update_body = {
        "full_name": "กิตติพงษ์ แสงทอง (อัปเดต)",
        "date_of_birth": "1998-07-15",
        "gender": "M",
        "phone": "082-999-8888",
        "blood_type": "AB",
    }
    st, p_updated = api_call("PUT", f"/api/v1/patients/{created_pid}", p_update_body)
    v_st, v_body = api_call("GET", f"/api/v1/patients/{created_pid}")
    record_case(
        results, "TC-03", "FR-03", "Update Patient (สำเร็จ)",
        "PUT", f"/api/v1/patients/{created_pid}", p_update_body, 200, st, p_updated,
        passed=(st == 200 and v_st == 200 and v_body.get("phone") == "082-999-8888" and v_body.get("blood_type") == "AB"),
        verification={"method": "GET", "path": f"/api/v1/patients/{created_pid}", "status": v_st, "body": v_body},
    )

    st, p_deleted = api_call("DELETE", f"/api/v1/patients/{created_pid}")
    v_st, v_body = api_call("GET", f"/api/v1/patients/{created_pid}")
    record_case(
        results, "TC-04", "FR-04", "Delete Patient ที่ไม่มีประวัติอ้างอิง (สำเร็จ)",
        "DELETE", f"/api/v1/patients/{created_pid}", None, 200, st, p_deleted,
        passed=(st == 200 and v_st == 404),
        verification={"method": "GET", "path": f"/api/v1/patients/{created_pid}", "status": v_st, "body": v_body},
    )

    # ------------------------------------------------------------------
    # CRUD 2: Diseases (TC-05 .. TC-08)
    # ------------------------------------------------------------------
    d_create_body = {
        "disease_code": "A90",
        "disease_name": "Dengue Fever",
        "category": "Infectious",
        "is_chronic": False,
        "description": "โรคไข้เลือดออกจากไวรัสเดงกี",
    }
    st, d_created = api_call("POST", "/api/v1/diseases", d_create_body)
    created_did = d_created.get("disease_id") if isinstance(d_created, dict) else None
    v_st, v_body = api_call("GET", f"/api/v1/diseases/{created_did}") if created_did else (0, None)
    record_case(
        results, "TC-05", "FR-05", "Create Disease (สำเร็จ)",
        "POST", "/api/v1/diseases", d_create_body, 201, st, d_created,
        passed=(st == 201 and created_did is not None and v_st == 200 and v_body.get("disease_code") == "A90"),
        verification={"method": "GET", "path": f"/api/v1/diseases/{created_did}", "status": v_st, "body": v_body},
    )

    st, d_list = api_call("GET", "/api/v1/diseases?category=Infectious")
    record_case(
        results, "TC-06", "FR-06", "Read Disease List / Filter (สำเร็จ)",
        "GET", "/api/v1/diseases?category=Infectious", None, 200, st, d_list,
        passed=(st == 200 and isinstance(d_list, list) and any(d["disease_code"] == "A90" for d in d_list)),
    )

    d_update_body = {
        "disease_name": "Dengue Fever (Classic)",
        "category": "Infectious",
        "is_chronic": False,
        "description": "โรคไข้เลือดออกชนิดคลาสสิก พาหะโดยยุงลาย",
    }
    st, d_updated = api_call("PUT", f"/api/v1/diseases/{created_did}", d_update_body)
    v_st, v_body = api_call("GET", f"/api/v1/diseases/{created_did}")
    record_case(
        results, "TC-07", "FR-07", "Update Disease (สำเร็จ)",
        "PUT", f"/api/v1/diseases/{created_did}", d_update_body, 200, st, d_updated,
        passed=(st == 200 and v_st == 200 and v_body.get("disease_name") == "Dengue Fever (Classic)"),
        verification={"method": "GET", "path": f"/api/v1/diseases/{created_did}", "status": v_st, "body": v_body},
    )

    st, d_deleted = api_call("DELETE", f"/api/v1/diseases/{created_did}")
    v_st, v_body = api_call("GET", f"/api/v1/diseases/{created_did}")
    record_case(
        results, "TC-08", "FR-08", "Delete Disease ที่ไม่มีประวัติอ้างอิง (สำเร็จ)",
        "DELETE", f"/api/v1/diseases/{created_did}", None, 200, st, d_deleted,
        passed=(st == 200 and v_st == 404),
        verification={"method": "GET", "path": f"/api/v1/diseases/{created_did}", "status": v_st, "body": v_body},
    )

    # ------------------------------------------------------------------
    # CRUD 3: Patient_Diseases Join Table (TC-09 .. TC-12)
    # ------------------------------------------------------------------
    pd_create_body = {
        "patient_id": 3,
        "disease_id": 3,
        "diagnosed_date": "2026-03-10",
        "severity": "moderate",
        "status": "active",
        "notes": "ตรวจพบความดันสูง 150/95 mmHg เริ่มปรับพฤติกรรม",
    }
    st, pd_created = api_call("POST", "/api/v1/patient-diseases", pd_create_body)
    created_rid = pd_created.get("record_id") if isinstance(pd_created, dict) else None
    record_case(
        results, "TC-09", "FR-09", "Create Patient_Disease ในตารางเชื่อม (สำเร็จ)",
        "POST", "/api/v1/patient-diseases", pd_create_body, 201, st, pd_created,
        passed=(
            st == 201
            and created_rid is not None
            and pd_created.get("patient_hn") == "HN-0003"
            and pd_created.get("disease_code") == "I10"
        ),
    )

    st, pd_list = api_call("GET", f"/api/v1/patient-diseases?patient_id=3")
    record_case(
        results, "TC-10", "FR-10", "Read ตารางเชื่อมพร้อมข้อมูลจาก Patients และ Diseases (JOIN)",
        "GET", "/api/v1/patient-diseases?patient_id=3", None, 200, st, pd_list,
        passed=(
            st == 200
            and isinstance(pd_list, list)
            and len(pd_list) >= 1
            and pd_list[0].get("patient_name") == "วิชัย มั่นคง"
            and pd_list[0].get("disease_name") == "Essential Hypertension"
        ),
    )

    pd_update_body = {
        "severity": "mild",
        "status": "recovered",
        "recovered_date": "2026-03-20",
        "notes": "ความดันกลับสู่เกณฑ์ปกติหลังควบคุมอาหาร",
    }
    st, pd_updated = api_call("PATCH", f"/api/v1/patient-diseases/{created_rid}", pd_update_body)
    v_st, v_body = api_call("GET", f"/api/v1/patient-diseases/{created_rid}")
    record_case(
        results, "TC-11", "FR-11", "Update ตารางเชื่อม (เปลี่ยนสถานะเป็น recovered พร้อมวันที่หาย)",
        "PATCH", f"/api/v1/patient-diseases/{created_rid}", pd_update_body, 200, st, pd_updated,
        passed=(
            st == 200
            and v_st == 200
            and v_body.get("status") == "recovered"
            and v_body.get("recovered_date") == "2026-03-20"
        ),
        verification={"method": "GET", "path": f"/api/v1/patient-diseases/{created_rid}", "status": v_st, "body": v_body},
    )

    # Create a second join record to test Soft Cancel (DELETE) cleanly
    pd_cancel_seed = {
        "patient_id": 3,
        "disease_id": 1,
        "diagnosed_date": "2026-03-18",
        "severity": "mild",
        "status": "active",
        "notes": "บันทึกผิดรายการ เตรียมทดสอบยกเลิก",
    }
    _, pd_to_cancel = api_call("POST", "/api/v1/patient-diseases", pd_cancel_seed)
    cancel_rid = pd_to_cancel["record_id"]

    st, pd_cancelled = api_call("DELETE", f"/api/v1/patient-diseases/{cancel_rid}")
    v_st, v_body = api_call("GET", f"/api/v1/patient-diseases/{cancel_rid}")
    list_st, list_default = api_call("GET", "/api/v1/patient-diseases?patient_id=3")
    hidden_in_default = list_st == 200 and all(r["record_id"] != cancel_rid for r in list_default)
    record_case(
        results, "TC-12", "FR-12", "Delete (Soft Cancel) ตารางเชื่อม -> status='cancelled' และซ่อนจาก list ปกติ",
        "DELETE", f"/api/v1/patient-diseases/{cancel_rid}", None, 200, st, pd_cancelled,
        passed=(st == 200 and v_st == 200 and v_body.get("status") == "cancelled" and hidden_in_default),
        verification={
            "get_by_id": {"status": v_st, "record_status": v_body.get("status")},
            "hidden_in_default_list": hidden_in_default,
        },
    )

    # ------------------------------------------------------------------
    # Negative / Validation / Business Rules / Delete Policy (TC-13 .. TC-19)
    # ------------------------------------------------------------------
    bad_val_body = {
        "hn": "BADHN",
        "full_name": "A",
        "date_of_birth": "1995-01-01",
        "gender": "X",
    }
    st, err_val = api_call("POST", "/api/v1/patients", bad_val_body)
    record_case(
        results, "TC-13", "FR-01", "Validation Fail (hn ผิดรูปแบบ, full_name สั้น, gender ผิด)",
        "POST", "/api/v1/patients", bad_val_body, 422, st, err_val,
        passed=(st == 422 and isinstance(err_val, dict) and err_val.get("error_layer") == "validation"),
    )

    missing_fk_body = {
        "patient_id": 9999,
        "disease_id": 1,
        "diagnosed_date": "2026-03-10",
        "severity": "mild",
        "status": "active",
    }
    st, err_fk = api_call("POST", "/api/v1/patient-diseases", missing_fk_body)
    record_case(
        results, "TC-14", "FR-09", "อ้างรหัสผู้ป่วยที่ไม่มีอยู่จริง (Non-existent FK -> 404)",
        "POST", "/api/v1/patient-diseases", missing_fk_body, 404, st, err_fk,
        passed=(st == 404 and err_fk.get("error_code") == "PATIENT_NOT_FOUND"),
    )

    # Patient 2 already has active Disease 1 from seed data -> triggers BR-02!
    dup_active_body = {
        "patient_id": 2,
        "disease_id": 1,
        "diagnosed_date": "2026-03-12",
        "severity": "moderate",
        "status": "active",
    }
    _, before_list = api_call("GET", "/api/v1/patient-diseases?patient_id=2&disease_id=1")
    st, err_dup = api_call("POST", "/api/v1/patient-diseases", dup_active_body)
    _, after_list = api_call("GET", "/api/v1/patient-diseases?patient_id=2&disease_id=1")
    record_case(
        results, "TC-15", "BR-02", "ผิดกติกาธุรกิจ: บันทึกโรคเดิมสถานะ active ซ้อนกัน (HTTP 409)",
        "POST", "/api/v1/patient-diseases", dup_active_body, 409, st, err_dup,
        passed=(
            st == 409
            and err_dup.get("error_code") == "ACTIVE_DIAGNOSIS_EXISTS"
            and len(before_list) == len(after_list)
        ),
        verification={"rows_before": len(before_list), "rows_after": len(after_list)},
    )

    # Patient 2 DOB is 1995-08-22 -> diagnosed_date 1990-01-01 violates BR-04!
    before_dob_body = {
        "patient_id": 2,
        "disease_id": 2,
        "diagnosed_date": "1990-01-01",
        "severity": "mild",
        "status": "active",
    }
    st, err_dob = api_call("POST", "/api/v1/patient-diseases", before_dob_body)
    record_case(
        results, "TC-16", "BR-04", "ผิดกติกาธุรกิจ: วันที่วินิจฉัยเกิดก่อนวันเกิดผู้ป่วย (HTTP 400)",
        "POST", "/api/v1/patient-diseases", before_dob_body, 400, st, err_dob,
        passed=(
            st == 400
            and err_dob.get("error_layer") == "business_rule"
            and err_dob.get("error_code") == "DIAGNOSED_BEFORE_BIRTH"
        ),
    )

    # Patient 1 is referenced in patient_diseases -> PostgreSQL ON DELETE RESTRICT -> 409
    st, err_del_p = api_call("DELETE", "/api/v1/patients/1")
    v_st, v_p1 = api_call("GET", "/api/v1/patients/1")
    record_case(
        results, "TC-17", "BR-03", "ลบ Patient ที่ยังมีประวัติอ้างอิง -> ปฏิเสธด้วย FK ON DELETE RESTRICT (409)",
        "DELETE", "/api/v1/patients/1", None, 409, st, err_del_p,
        passed=(
            st == 409
            and err_del_p.get("error_layer") == "database"
            and err_del_p.get("error_code") == "REFERENCED_RECORD_EXISTS"
            and v_st == 200
        ),
        verification={"patient_still_exists": v_st == 200, "hn": v_p1.get("hn") if isinstance(v_p1, dict) else None},
    )

    # Disease 1 is referenced in patient_diseases -> PostgreSQL ON DELETE RESTRICT -> 409
    st, err_del_d = api_call("DELETE", "/api/v1/diseases/1")
    v_st, v_d1 = api_call("GET", "/api/v1/diseases/1")
    record_case(
        results, "TC-18", "BR-03", "ลบ Disease ที่ยังมีประวัติอ้างอิง -> ปฏิเสธด้วย FK ON DELETE RESTRICT (409)",
        "DELETE", "/api/v1/diseases/1", None, 409, st, err_del_d,
        passed=(
            st == 409
            and err_del_d.get("error_layer") == "database"
            and err_del_d.get("error_code") == "REFERENCED_RECORD_EXISTS"
            and v_st == 200
        ),
        verification={"disease_still_exists": v_st == 200, "disease_code": v_d1.get("disease_code") if isinstance(v_d1, dict) else None},
    )

    # Attempt to PATCH the cancelled record from TC-12 -> BR-05 -> 409
    patch_cancelled_body = {"notes": "ลองแก้ไขรายการที่ถูกยกเลิกไปแล้ว"}
    st, err_cancel_edit = api_call("PATCH", f"/api/v1/patient-diseases/{cancel_rid}", patch_cancelled_body)
    record_case(
        results, "TC-19", "BR-05", "แก้ไขรายการวินิจฉัยที่ถูกยกเลิกไปแล้ว (HTTP 409)",
        "PATCH", f"/api/v1/patient-diseases/{cancel_rid}", patch_cancelled_body, 409, st, err_cancel_edit,
        passed=(st == 409 and err_cancel_edit.get("error_code") == "RECORD_ALREADY_CANCELLED"),
    )

    # ------------------------------------------------------------------
    # Persistence Setup for TC-20 (Before docker compose down / up)
    # ------------------------------------------------------------------
    persist_body = {
        "hn": "HN-9001",
        "full_name": "ทดสอบ คงอยู่ถาวร",
        "date_of_birth": "2000-01-15",
        "gender": "F",
        "phone": "080-900-1000",
        "blood_type": "O",
    }
    st, persist_p = api_call("POST", "/api/v1/patients", persist_body)
    persist_pid = persist_p.get("patient_id") if isinstance(persist_p, dict) else None
    record_case(
        results, "TC-20a", "NFR-03", "สร้างข้อมูลก่อนหยุด Docker เพื่อทดสอบ Volume Persistence",
        "POST", "/api/v1/patients", persist_body, 201, st, persist_p,
        passed=(st == 201 and persist_pid is not None),
    )

    out_dir = Path(__file__).resolve().parent.parent / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test_results.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    passed_count = sum(1 for r in results if r["status"] == "Pass")
    print(f"\nSummary: {passed_count}/{len(results)} passed. Saved to {out_path}")
    print(f"PERSIST_PATIENT_ID={persist_pid}")
    return 0 if passed_count == len(results) else 1


def verify_persistence(patient_id: int) -> int:
    st, body = api_call("GET", f"/api/v1/patients/{patient_id}")
    passed = st == 200 and isinstance(body, dict) and body.get("hn") == "HN-9001"
    print(f"[{'PASS' if passed else 'FAIL'}] TC-20b (NFR-03) GET /api/v1/patients/{patient_id} after restart -> HTTP {st}")
    print(json.dumps(body, ensure_ascii=False, indent=2))

    out_path = Path(__file__).resolve().parent.parent / "evidence" / "test_results.json"
    if out_path.exists():
        results = json.loads(out_path.read_text(encoding="utf-8"))
        results.append(
            {
                "tc_id": "TC-20b",
                "req_id": "NFR-03",
                "title": "อ่านข้อมูลเดิมหลัง docker compose down และ up -d ด้วย volume เดิม",
                "method": "GET",
                "url": f"{BASE_URL}/api/v1/patients/{patient_id}",
                "request_body": None,
                "expected_status": 200,
                "actual_status": st,
                "response_body": body,
                "verification": {"persisted_hn": body.get("hn") if isinstance(body, dict) else None},
                "status": "Pass" if passed else "Fail",
            }
        )
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if passed else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-persistence", type=int, default=None)
    args = parser.parse_args()
    if args.verify_persistence is not None:
        return verify_persistence(args.verify_persistence)
    return run_suite()


if __name__ == "__main__":
    sys.exit(main())
