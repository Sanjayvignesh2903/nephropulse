"""Deterministic clinical metadata helpers: patient full names, allergies & follow-up dates."""

from __future__ import annotations

import hashlib
from typing import Iterable, List, Optional

FEMALE_NAMES: List[str] = [
    "Meenakshi Sundaram",
    "Lakshmi Narayanan",
    "Ananya Krishnan",
    "Priyanka Nair",
    "Kavitha Subramanian",
    "Deepa Balasubramanian",
    "Divya Venkatesh",
    "Revathi Raman",
    "Sneha Iyer",
    "Aishwarya Menon",
    "Fatima Begum",
    "Sadia Rahman",
    "Maria Fernandes",
    "Elizabeth Thomas",
    "Harpreet Kaur",
    "Sunita Sharma",
    "Meera Patel",
    "Neha Deshmukh",
    "Pooja Kulkarni",
    "Shruti Rao",
    "Rekha Gupta",
    "Geetha Rajagopal",
    "Padma Murthy",
    "Vidya Shetty",
    "Sarah Mathews",
    "Grace Joseph",
    "Nandini Bose",
    "Ritu Agarwal",
    "Bhavna Joshi",
    "Swati Mishra",
]

MALE_NAMES: List[str] = [
    "Rajesh Kumar",
    "Senthil Nathan",
    "Karthik Subramanian",
    "Arvind Krishnan",
    "Suresh Babu",
    "Vijayakumar Pillai",
    "Ramesh Iyer",
    "Manoj Nair",
    "Mohammed Arif",
    "Imran Siddiqui",
    "David Samuel",
    "Joseph Mathew",
    "Gurpreet Singh",
    "Amit Sharma",
    "Vikram Patel",
    "Rohan Deshmukh",
    "Prakash Kulkarni",
    "Sanjay Rao",
    "Deepak Gupta",
    "Murali Rajagopal",
    "Narayanan Murthy",
    "Kiran Shetty",
    "Thomas George",
    "Anthony D'Souza",
    "Siddharth Bose",
    "Nikhil Agarwal",
    "Ashish Joshi",
    "Vivek Mishra",
    "Ganesh Venkat",
    "Harish Reddy",
]

ALLERGY_POOL: List[List[str]] = [
    [],
    [],
    [],
    ["Sulfa Drugs"],
    ["Penicillin"],
    ["NSAIDs"],
    ["Contrast Dye"],
    ["ACE Inhibitors"],
    ["Sulfa Drugs", "Penicillin"],
    [],
    [],
    ["Aspirin"],
]

EXPLICIT_NAMES = {
    "NP-PT-00077": "Meenakshi Sundaram",
    "NP-PT-00040": "Rajesh Kumar",
}

EXPLICIT_ALLERGIES = {
    "NP-PT-00077": ["Sulfa Drugs"],
    "NP-PT-00040": ["Penicillin"],
}


def _stable_index(seed: str, mod: int) -> int:
    digest = hashlib.md5(seed.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % mod


def get_default_patient_name(patient_id: str, is_female: bool) -> str:
    if patient_id in EXPLICIT_NAMES:
        return EXPLICIT_NAMES[patient_id]
    pool = FEMALE_NAMES if is_female else MALE_NAMES
    return pool[_stable_index(patient_id, len(pool))]


def get_default_allergies(patient_id: str) -> List[str]:
    if patient_id in EXPLICIT_ALLERGIES:
        return list(EXPLICIT_ALLERGIES[patient_id])
    return list(ALLERGY_POOL[_stable_index(f"allergy:{patient_id}", len(ALLERGY_POOL))])


def compute_next_followup(risk_tier: str, statuses: Iterable[str]) -> str:
    status_list = list(statuses)
    if any(s == "APPROVED" for s in status_list):
        tier = (risk_tier or "").upper()
        if tier == "CRITICAL":
            return "Repeat Renal Panel · Due in 14 days"
        if tier == "HIGH":
            return "Repeat Renal Panel · Due in 30 days"
        if tier in ("MEDIUM", "MODERATE"):
            return "Repeat Renal Panel · Due in 60 days"
        return "Repeat Renal Panel · Due in 90 days"
    return "Unscheduled"


def resolve_clinician_role_label(actor_stamp: Optional[str]) -> str:
    if not actor_stamp:
        return "Pending Review"
    lower = actor_stamp.lower()
    if "doctor" in lower or actor_stamp.upper().startswith("DR-"):
        return "Doctor Signed Off"
    return "Nurse Reviewed"
