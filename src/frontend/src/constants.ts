/** Clinical thresholds used across the workbench. Do not scatter these literals. */
export const EGFR_EHR_ALERT = 60
/** KDIGO rapid progression: loss steeper than this, mL/min/1.73m²/year. */
export const RAPID_PROGRESSION_LOSS = 5
/** Serum potassium at or above this blocks ACEi/ARB initiation. */
export const HYPERKALEMIA_BLOCK = 5.2

/** FastAPI rejects worklist limit above 200 (`Query(le=200)`). */
export const WORKLIST_FETCH_LIMIT = 200
export const PATIENT_FETCH_CONCURRENCY = 6
export const FLAGSHIP_PATIENT_ID = 'NP-PT-00077'
export const DEFAULT_NURSE_ID = 'RN-PRIYA-104'
export const NURSE_STORAGE_KEY = 'nephropulse.nurseId'
