# ADE Database - Quick Start Guide

## ✅ What's Ready

Your ADE detection database is fully set up and ready to use!

### Database Files
- **`ade_database.db`** - Main DuckDB database with all data
- **`clinical_notes_by_encounter.csv`** - 2,446 processed clinical notes
- **`ade_detection_dataset.csv`** - 938 records ready for ML/AI analysis
- **`ade_sample.csv`** - 100 sample records for testing

### Data Loaded
- ✅ 55 patients
- ✅ 2,446 encounters (100% matched)
- ✅ 2,150 medications
- ✅ 1,905 conditions
- ✅ 2,446 clinical notes
- ✅ 24 allergies
- ✅ 8,260 procedures
- ✅ 31,085 observations

## 🚀 How to Use

### Option 1: Interactive Query Tool (Easiest)
```bash
python3 query_ade.py
```
This gives you a menu with common queries:
- View tables
- Search patients
- Find polypharmacy cases
- Export data
- Run custom SQL

### Option 2: Python Script
```python
import duckdb

conn = duckdb.connect('ade_database.db')

# Get encounters with medications
df = conn.execute("""
    SELECT 
        patient_name,
        encounter_date,
        medications,
        conditions
    FROM ade_analysis
    WHERE medications IS NOT NULL
    LIMIT 10
""").df()

print(df)
conn.close()
```

### Option 3: DuckDB CLI
```bash
duckdb ade_database.db
```

Then run SQL:
```sql
SELECT * FROM ade_analysis LIMIT 5;
.tables
.schema ade_analysis
```

### Option 4: Load CSV Directly
```python
import pandas as pd

# Pre-built ADE dataset
df = pd.read_csv('ade_detection_dataset.csv')
print(df.head())
```

## 📊 Key Views

### `ade_analysis` - Complete Patient Records
Joins everything together:
- Patient demographics
- Encounter details
- Clinical notes
- Medications (aggregated)
- Conditions (aggregated)
- Allergies (aggregated)

### `medication_encounters` - Medication Focus
Detailed medication-level records for ADE detection

## 🔍 Sample Queries

### Find patients on multiple medications
```sql
SELECT patient_name, medications
FROM ade_analysis
WHERE medications LIKE '%:%'
LIMIT 10;
```

### Search by medication name
```sql
SELECT * FROM medications
WHERE DESCRIPTION LIKE '%insulin%'
LIMIT 10;
```

### Timeline for a patient
```sql
SELECT encounter_date, medications, conditions
FROM ade_analysis
WHERE patient_name LIKE '%Smith%'
ORDER BY encounter_date;
```

## 📁 All Available Scripts

1. **`query_ade.py`** - Interactive query tool (START HERE)
2. **`explore_ade_data.py`** - Comprehensive data exploration
3. **`Ingestion.py`** - Clinical notes processing
4. **`ade_database.py`** - Database setup
5. **`duckdb_demo.py`** - DuckDB tutorial
6. **`explore_demo_db.py`** - Database viewer

## 🎯 Next Steps for ADE Detection

1. **Pattern Analysis**
   - Identify medication-condition correlations
   - Detect temporal patterns
   - Flag high-risk combinations

2. **LLM Integration**
   - Use clinical notes for context
   - Generate explanations
   - Classify severity

3. **Risk Scoring**
   - Calculate ADE probabilities
   - Identify high-risk patients
   - Prioritize for review

## 💡 Tips

- All data is synthetic (Synthea) - safe for testing
- Database is persistent - changes are saved
- Views are virtual - query them like tables
- Use `query_ade.py` for quick exploration
- Check `README.md` for detailed documentation

## 🆘 Help

- **See all tables**: Run `query_ade.py` → Option 1
- **Find a patient**: Run `query_ade.py` → Option 4
- **Export data**: Run `query_ade.py` → Option 9
- **Custom queries**: Run `query_ade.py` → Option 8

---

**Status**: ✅ Ready for ADE detection and analysis!
