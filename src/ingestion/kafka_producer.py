"""Simulated HL7/FHIR Lab Stream Producer (Kafka + FastAPI HTTP Bridge).

Supports two modes for reliable Mentor & Live Demos:
1. HTTP Bridge Mode (Default): Streams real lab events from `data/raw/longitudinal_labs.parquet`
   directly to the FastAPI `/api/v1/ingest/lab` endpoint to trigger live LangGraph re-scoring.
2. Kafka Topic Mode: Publishes JSON payloads to `nephropulse.lab.observations` when
   a Kafka broker (`localhost:9092`) and `kafka-python` are active.
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Dict, Optional
import httpx
import pandas as pd


def stream_demo_lab_events(
    patient_id: str = "NP-PT-00077",
    api_base_url: str = "http://127.0.0.1:8000",
    kafka_bootstrap: Optional[str] = None,
    topic: str = "nephropulse.lab.observations",
) -> Dict:
    """Streams a simulated follow-up lab observation for a rapid progressor."""
    labs_df = pd.read_parquet("data/raw/longitudinal_labs.parquet")
    p_labs = labs_df[labs_df["patient_id"] == patient_id].sort_values("measurement_date")
    if len(p_labs) == 0:
        raise ValueError(f"Patient {patient_id} not found in longitudinal_labs.parquet")

    last_row = p_labs.iloc[-1]
    next_date = (pd.to_datetime(last_row["measurement_date"]) + pd.Timedelta(days=90)).date().isoformat()

    event_payload = {
        "patient_id": patient_id,
        "measurement_date": next_date,
        "serum_creatinine": round(float(last_row["serum_creatinine"]) + 0.14, 2),
        "uacr": round(float(last_row["uacr"]) * 1.25, 1),
        "systolic_bp": int(last_row["systolic_bp"]) + 6,
        "diastolic_bp": int(last_row["diastolic_bp"]) + 4,
        "hba1c": round(float(last_row["hba1c"]) + 0.2, 1),
    }

    if kafka_bootstrap:
        try:
            from kafka import KafkaProducer
            producer = KafkaProducer(
                bootstrap_servers=kafka_bootstrap,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            )
            producer.send(topic, event_payload)
            producer.flush()
            print(f"[KAFKA] Published lab event to {topic}: {event_payload}")
        except Exception as exc:
            print(f"[WARN] Kafka broker unavailable ({exc}); using HTTP API bridge.")

    url = f"{api_base_url}/api/v1/ingest/lab"
    resp = httpx.post(url, json=event_payload, timeout=15.0)
    resp.raise_for_status()
    result = resp.json()
    print(f"[API] Ingested event for {patient_id} -> eGFR={result['latest_egfr']} | Slope={result['egfr_slope']} | Risk={result['xgb_risk_prob']:.1%} ({result['risk_tier']})")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stream simulated CKD lab event to NephroPulse.")
    parser.add_argument("--patient-id", default="NP-PT-00077")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--kafka", default=None, help="Optional Kafka bootstrap server (e.g., localhost:9092)")
    args = parser.parse_args()
    stream_demo_lab_events(patient_id=args.patient_id, api_base_url=args.api_url, kafka_bootstrap=args.kafka)
