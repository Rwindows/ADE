#!/usr/bin/env python3
"""
ADE Database Explorer
Interactive queries and analysis of the ADE database
"""

import duckdb
import pandas as pd

print("=== ADE Database Explorer ===\n")

# Connect to the database
conn = duckdb.connect('ade_database.db')

# 1. Show available tables and views
print("1. Available Tables and Views:")
tables = conn.execute("""
    SELECT table_name, table_type 
    FROM information_schema.tables 
    WHERE table_schema = 'main'
    ORDER BY table_type, table_name
""").df()
print(tables)

# 2. Patient demographics
print("\n2. Patient Demographics:")
demographics = conn.execute("""
    SELECT 
        GENDER,
        RACE,
        COUNT(*) as patient_count,
        ROUND(AVG(DATE_DIFF('year', BIRTHDATE, CURRENT_DATE)), 1) as avg_age
    FROM patients
    GROUP BY GENDER, RACE
    ORDER BY patient_count DESC
""").df()
print(demographics)

# 3. Most common medications
print("\n3. Top 10 Most Prescribed Medications:")
top_meds = conn.execute("""
    SELECT 
        DESCRIPTION as medication,
        COUNT(*) as prescription_count,
        COUNT(DISTINCT PATIENT) as unique_patients
    FROM medications
    WHERE DESCRIPTION IS NOT NULL
    GROUP BY DESCRIPTION
    ORDER BY prescription_count DESC
    LIMIT 10
""").df()
print(top_meds)

# 4. Most common conditions
print("\n4. Top 10 Most Common Conditions:")
top_conditions = conn.execute("""
    SELECT 
        DESCRIPTION as condition,
        COUNT(*) as occurrence_count,
        COUNT(DISTINCT PATIENT) as unique_patients
    FROM conditions
    WHERE DESCRIPTION IS NOT NULL
    GROUP BY DESCRIPTION
    ORDER BY occurrence_count DESC
    LIMIT 10
""").df()
print(top_conditions)

# 5. Encounters with multiple medications (potential ADE risk)
print("\n5. Encounters with Multiple Medications (Polypharmacy):")
polypharmacy = conn.execute("""
    SELECT 
        e.Id as encounter_id,
        p.FIRST || ' ' || p.LAST as patient_name,
        DATE(e.START) as encounter_date,
        COUNT(DISTINCT m.DESCRIPTION) as medication_count,
        STRING_AGG(DISTINCT m.DESCRIPTION, '; ') as medications
    FROM encounters e
    INNER JOIN patients p ON e.PATIENT = p.Id
    INNER JOIN medications m ON e.Id = m.ENCOUNTER
    GROUP BY e.Id, p.FIRST, p.LAST, e.START
    HAVING COUNT(DISTINCT m.DESCRIPTION) >= 3
    ORDER BY medication_count DESC
    LIMIT 5
""").df()
print(polypharmacy)

# 6. Medication-condition pairs (for ADE pattern detection)
print("\n6. Common Medication-Condition Pairs:")
med_condition_pairs = conn.execute("""
    SELECT 
        m.DESCRIPTION as medication,
        c.DESCRIPTION as condition,
        COUNT(*) as co_occurrence_count
    FROM medications m
    INNER JOIN conditions c ON m.ENCOUNTER = c.ENCOUNTER
    WHERE m.DESCRIPTION IS NOT NULL 
    AND c.DESCRIPTION IS NOT NULL
    GROUP BY m.DESCRIPTION, c.DESCRIPTION
    HAVING COUNT(*) >= 3
    ORDER BY co_occurrence_count DESC
    LIMIT 10
""").df()
print(med_condition_pairs)

# 7. Timeline analysis - encounters per year
print("\n7. Encounter Timeline (by year):")
timeline = conn.execute("""
    SELECT 
        YEAR(START) as year,
        COUNT(*) as encounter_count,
        COUNT(DISTINCT PATIENT) as unique_patients
    FROM encounters
    GROUP BY YEAR(START)
    ORDER BY year DESC
""").df()
print(timeline)

# 8. Patients with allergies and their medications
print("\n8. Patients with Allergies (potential ADE risk):")
allergy_patients = conn.execute("""
    SELECT 
        p.FIRST || ' ' || p.LAST as patient_name,
        STRING_AGG(DISTINCT a.DESCRIPTION, '; ') as allergies,
        COUNT(DISTINCT m.DESCRIPTION) as medication_count
    FROM patients p
    INNER JOIN allergies a ON p.Id = a.PATIENT
    LEFT JOIN medications m ON p.Id = m.PATIENT
    GROUP BY p.Id, p.FIRST, p.LAST
    ORDER BY medication_count DESC
    LIMIT 5
""").df()
print(allergy_patients)

# 9. Sample complete patient record
print("\n9. Sample Complete Patient Record:")
sample_patient = conn.execute("""
    SELECT 
        patient_name,
        GENDER,
        encounter_date,
        encounter_description,
        medications,
        conditions,
        LEFT(clinical_note, 150) as note_preview
    FROM ade_analysis
    WHERE medications IS NOT NULL 
    AND conditions IS NOT NULL
    LIMIT 1
""").df()
print(sample_patient)

# 10. Export query for ADE detection
print("\n10. Creating ADE Detection Dataset:")
ade_dataset = conn.execute("""
    SELECT 
        patient_id,
        patient_name,
        GENDER,
        RACE,
        encounter_date,
        encounter_reason,
        medications,
        conditions,
        allergies,
        clinical_note
    FROM ade_analysis
    WHERE medications IS NOT NULL
    ORDER BY encounter_date DESC
""").df()

print(f"   Total records for ADE analysis: {len(ade_dataset)}")
print(f"   Saving to ade_detection_dataset.csv...")
ade_dataset.to_csv('ade_detection_dataset.csv', index=False)
print("   ✓ Dataset saved")

# Summary statistics
print("\n=== Summary Statistics ===")
summary = conn.execute("""
    SELECT 
        'Total Patients' as metric, COUNT(DISTINCT Id) as value FROM patients
    UNION ALL
    SELECT 'Total Encounters', COUNT(*) FROM encounters
    UNION ALL
    SELECT 'Total Medications', COUNT(*) FROM medications
    UNION ALL
    SELECT 'Total Conditions', COUNT(*) FROM conditions
    UNION ALL
    SELECT 'Total Clinical Notes', COUNT(*) FROM clinical_notes
    UNION ALL
    SELECT 'Patients with Allergies', COUNT(DISTINCT PATIENT) FROM allergies
    UNION ALL
    SELECT 'Encounters with Meds', COUNT(DISTINCT ENCOUNTER) FROM medications
    UNION ALL
    SELECT 'Encounters with Conditions', COUNT(DISTINCT ENCOUNTER) FROM conditions
""").df()
print(summary)

print("\n=== Database Ready for ADE Detection ===")
print("Next steps:")
print("1. Use ade_detection_dataset.csv for ML/LLM analysis")
print("2. Query ade_analysis view for specific cases")
print("3. Join with additional tables as needed")

conn.close()
