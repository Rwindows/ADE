# ADE Detection: LLM Synthesis vs Logistic Regression

## Overview
This research project compares **LLM-based synthesis** with **Logistic Regression** for Adverse Drug Event (ADE) detection using synthetic Synthea healthcare data.

## What Was Accomplished

### 1. Data Ingestion ✅
- **Script:** `Ingestion.py`
- **Input:** 55 patient text files from `Data/output/text/`
- **Output:** `clinical_notes_by_encounter.csv`
- **Result:** 2,446 encounter notes successfully matched to encounter IDs

### 2. Database Creation ✅
- **Script:** `ade_database.py`
- **Database:** `ade_database.db` (DuckDB)
- **Tables Loaded:**
  - `patients` (55 rows)
  - `encounters` (2,446 rows)
  - `medications` (2,150 rows)
  - `conditions` (1,905 rows)
  - `allergies` (24 rows)
  - `procedures` (8,260 rows)
  - `observations` (31,085 rows)
  - `clinical_notes` (2,446 rows)

### 3. Analysis Views Created ✅
- **`ade_analysis`**: Comprehensive view joining all patient data
- **`medication_encounters`**: Medication-focused view for ADE detection

### 4. Data Exploration ✅
- **Script:** `explore_ade_data.py`
- **Output:** `ade_detection_dataset.csv` (938 records ready for analysis)

## Database Structure

```
ade_database.db
├── Tables
│   ├── patients          (demographics)
│   ├── encounters        (visit records)
│   ├── medications       (prescriptions)
│   ├── conditions        (diagnoses)
│   ├── allergies         (patient allergies)
│   ├── procedures        (medical procedures)
│   ├── observations      (lab results, vitals)
│   └── clinical_notes    (encounter narratives)
│
└── Views
    ├── ade_analysis      (comprehensive joined view)
    └── medication_encounters (medication-focused)
```

## Key Statistics

- **Total Patients:** 55
- **Total Encounters:** 2,446
- **Encounters with Medications:** 929
- **Encounters with Conditions:** 1,209
- **Patients with Allergies:** 4
- **100% Match Rate:** All clinical notes matched to encounters

## Top Findings

### Most Prescribed Medications
1. Hydrochlorothiazide 25 MG (233 prescriptions)
2. Cisplatin 50 MG Injection (219)
3. PACLitaxel 100 MG Injection (219)
4. Insulin isophane/regular (192)
5. Lisinopril 10 MG (173)

### Most Common Conditions
1. Medication review due (322 occurrences)
2. Gingivitis (157)
3. Stress (144)
4. Full-time employment (131)
5. Part-time employment (80)

### Polypharmacy Cases
- Found encounters with up to **9 concurrent medications**
- High-risk patients identified for ADE monitoring

## Files Created

### Scripts
- `Ingestion.py` - Clinical notes ingestion
- `ade_database.py` - Database setup
- `explore_ade_data.py` - Data exploration
- `explore_demo_db.py` - DuckDB demo
- `duckdb_demo.py` - DuckDB tutorial
- `duckdb_ui_options.py` - UI options guide

### Data Files
- `ade_database.db` - Main DuckDB database
- `clinical_notes_by_encounter.csv` - Processed notes
- `ade_detection_dataset.csv` - ADE analysis dataset
- `ade_sample.csv` - Sample data (100 records)

### Configuration
- `pyproject.toml` - Python dependencies
- `Clinicalnotes.md` - Project documentation

## How to Use

### 1. Query the Database (Python)
```python
import duckdb

conn = duckdb.connect('ade_database.db')

# Get all encounters with medications
result = conn.execute("""
    SELECT * FROM ade_analysis 
    WHERE medications IS NOT NULL 
    LIMIT 10
""").df()

print(result)
conn.close()
```

### 2. Query the Database (CLI)
```bash
duckdb ade_database.db
```

Then run SQL:
```sql
SELECT patient_name, encounter_date, medications, conditions
FROM ade_analysis
WHERE medications IS NOT NULL
LIMIT 5;
```

### 3. Explore Pre-built Datasets
```python
import pandas as pd

# Load the ADE detection dataset
df = pd.read_csv('ade_detection_dataset.csv')
print(df.head())
```

## Next Steps for ADE Detection

### 1. Pattern Analysis
- Identify medication-condition correlations
- Detect temporal patterns (medication → condition)
- Flag high-risk medication combinations

### 2. LLM Integration
- Use clinical notes for context
- Generate ADE explanations
- Classify severity levels

### 3. Risk Scoring
- Calculate ADE probability scores
- Identify high-risk patients
- Prioritize cases for review

### 4. Validation
- Compare with known ADE databases
- Cross-reference with allergy data
- Validate temporal relationships

## Sample Queries

### Find patients with multiple medications
```sql
SELECT 
    patient_name,
    encounter_date,
    medications,
    conditions
FROM ade_analysis
WHERE medications LIKE '%:%'  -- Multiple meds separated by ;
ORDER BY encounter_date DESC
LIMIT 10;
```

### Find potential drug-condition conflicts
```sql
SELECT 
    m.DESCRIPTION as medication,
    c.DESCRIPTION as condition,
    COUNT(*) as occurrences
FROM medications m
JOIN conditions c ON m.ENCOUNTER = c.ENCOUNTER
GROUP BY m.DESCRIPTION, c.DESCRIPTION
HAVING COUNT(*) >= 5
ORDER BY occurrences DESC;
```

### Timeline of patient medications
```sql
SELECT 
    p.FIRST || ' ' || p.LAST as patient_name,
    DATE(m.START) as start_date,
    DATE(m.STOP) as stop_date,
    m.DESCRIPTION as medication,
    m.REASONDESCRIPTION as reason
FROM patients p
JOIN medications m ON p.Id = m.PATIENT
WHERE p.Id = 'YOUR_PATIENT_ID'
ORDER BY m.START;
```

## Dependencies

- Python 3.8+
- DuckDB >= 1.4.0
- Pandas >= 1.5.0

Install with:
```bash
pip install -e .
```

## Project Structure
```
ADE/
├── Data/
│   └── output/
│       ├── csv/          (Synthea structured data)
│       └── text/         (Clinical notes)
├── ade_database.db       (Main database)
├── Ingestion.py          (Data processing)
├── ade_database.py       (Database setup)
├── explore_ade_data.py   (Analysis)
└── README.md             (This file)
```

## Notes

- All data is **synthetic** (generated by Synthea)
- Safe for development and testing
- No real patient information
- Suitable for ML/AI model training

## Contact & Support

For questions about:
- DuckDB usage: See `duckdb_demo.py` and `duckdb_ui_options.py`
- Data structure: Check `explore_ade_data.py` output
- Clinical notes: Review `Clinicalnotes.md`

---

**Status:** ✅ Database ready for ADE detection and analysis
