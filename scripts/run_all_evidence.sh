#!/usr/bin/env bash
set -euo pipefail

echo "=== [1/7] Preparing environment (.env) ==="
if [ ! -f .env ]; then
  sed 's/CHANGE_ME_STRONG_PASSWORD/p06_dev_secret_2026/' .env.example > .env
fi
mkdir -p evidence

echo "=== [2/7] Building and starting fresh Docker stack (PostgreSQL 16 + FastAPI) ==="
docker compose down -v >/dev/null 2>&1 || true
docker compose up -d --build

echo "Waiting for FastAPI /health to become ready..."
for i in $(seq 1 45); do
  if curl -sf http://localhost:8000/health >/dev/null 2>&1; then
    echo "FastAPI is ready!"
    break
  fi
  sleep 2
done
curl -i -s http://localhost:8000/health | tee evidence/health_check.txt
echo ""

echo "=== [3/7] Capturing Docker status & PostgreSQL Database Schema (\\d+) ==="
{
  echo "$ docker compose ps"
  docker compose ps
  echo ""
  echo "$ docker volume ls --filter name=p06_pgdata"
  docker volume ls --filter name=p06_pgdata
} | tee evidence/docker_ps_before.txt

{
  echo "=== PostgreSQL Tables (\\dt) ==="
  docker compose exec -T db psql -U p06_user -d patient_disease_db -c "\dt"
  echo ""
  echo "=== Table: patients (\\d+ patients) ==="
  docker compose exec -T db psql -U p06_user -d patient_disease_db -c "\d+ patients"
  echo ""
  echo "=== Table: diseases (\\d+ diseases) ==="
  docker compose exec -T db psql -U p06_user -d patient_disease_db -c "\d+ diseases"
  echo ""
  echo "=== Table: patient_diseases (\\d+ patient_diseases) ==="
  docker compose exec -T db psql -U p06_user -d patient_disease_db -c "\d+ patient_diseases"
} | tee evidence/psql_schema.txt

echo "=== [4/7] Running Automated Test Suite (TC-01 .. TC-20a) ==="
python3 scripts/run_tests.py | tee evidence/test_run_log.txt
PERSIST_ID=$(grep -oE 'PERSIST_PATIENT_ID=[0-9]+' evidence/test_run_log.txt | cut -d= -f2)
echo "Captured persistence test patient_id = ${PERSIST_ID}"

echo "=== [5/7] Testing Docker Volume Persistence (NFR-03: TC-20b) ==="
{
  echo "$ docker compose down   (keeping named volume p06_pgdata)"
  docker compose down
  echo ""
  echo "$ docker volume ls --filter name=p06_pgdata"
  docker volume ls --filter name=p06_pgdata
  echo ""
  echo "$ docker compose up -d"
  docker compose up -d
} | tee evidence/docker_persistence.txt

echo "Waiting for FastAPI after restart..."
for i in $(seq 1 45); do
  if curl -sf http://localhost:8000/health >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

{
  echo ""
  echo "$ docker compose ps (after restart)"
  docker compose ps
  echo ""
  echo "$ curl -i http://localhost:8000/api/v1/patients/${PERSIST_ID}"
  curl -i -s "http://localhost:8000/api/v1/patients/${PERSIST_ID}"
  echo ""
  echo ""
  echo "=== PostgreSQL verification after restart ==="
  docker compose exec -T db psql -U p06_user -d patient_disease_db -c "SELECT patient_id, hn, full_name, date_of_birth, gender, blood_type FROM patients ORDER BY patient_id;"
} | tee -a evidence/docker_persistence.txt

python3 scripts/run_tests.py --verify-persistence "${PERSIST_ID}" | tee -a evidence/test_run_log.txt

echo "=== [6/7] Packaging evidence_bundle.zip ==="
rm -f evidence_bundle.zip
python3 - <<'PY'
import zipfile
from pathlib import Path

ev = Path("evidence")
with zipfile.ZipFile("evidence_bundle.zip", "w", zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(ev.rglob("*")):
        if p.is_file():
            zf.write(p, p.as_posix())
print("Created evidence_bundle.zip successfully!")
PY

echo "=== [7/7] Committing clean source & evidence back to GitHub (if in Codespaces) ==="
if [ -n "${CODESPACES:-}" ] && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  rm -f iit67-272-wst03-p06.zip
  git add -A
  git reset -- .env 2>/dev/null || true
  if ! git diff --cached --quiet; then
    git commit -m "Run Docker stack and add verified test evidence (TC-01..TC-20)" || true
    git push origin HEAD || true
  fi
fi

echo ""
echo "================================================================"
echo "ALL_EVIDENCE_COMPLETE=1"
echo "Swagger UI: http://localhost:8000/docs"
echo "================================================================"
