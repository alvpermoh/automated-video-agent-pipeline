import json
import uuid
import os
from datetime import datetime

PENDING_DIR = "data/jobs/pending"
os.makedirs(PENDING_DIR, exist_ok=True)

def create_final_test_job():
    job_id = f"final-success-test-{uuid.uuid4().hex[:6]}"
    job_data = {
        "job_id": job_id,
        "topic": "El futuro de la computación cuántica en 2030",
        "status": "pending",
        "timestamp": datetime.now().isoformat()
    }
    with open(os.path.join(PENDING_DIR, f"{job_id}.json"), "w") as f:
        json.dump(job_data, f)
    print(f"✅ Job final {job_id} creado.")

if __name__ == "__main__":
    create_final_test_job()
