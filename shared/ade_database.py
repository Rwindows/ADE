#!/usr/bin/env python3
"""
ADE Database Setup
Loads all clinical data into DuckDB and creates joined views for ADE detection
"""

import duckdb
import pandas as pd
from pathlib import Path

print("=== ADE Database Setup ===\n")

# Create persistent DuckDB database
db_path = 'ade_database.db'
conn = duckdb.connect(db_path)

print(f"Creating database: {db_path}")

# Load all CSV tables
print("\n1. Loading structured EHR tables...")

tables = {
    'patients': 'Data/output/csv/patients.csv',
    'encounters': 'Data/output/csv/encounters.csv',
    'medications': 'Data/output/csv/medications.csv',
    'conditions': 'Data/output/csv/conditions.csv',
    'allergies': 'Data/output/csv/allergies.csv',
    'procedures': 'Data/output/csv/procedures.csv',
    'observations': 'Data/output/csv/observations.csv'
}

for table_name, csv_path in tables.items():
    print(f"   Loading {table_name}...")
    conn.execute(f"""
        CREATE OR REPLACE TABLE {table_name} AS 
        SELECT * FROM read_csv_auto('{csv_path}')
    """)
    count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f"   ✓ {table_name}: {count:,} rows")

# Load clinical notes
print("\n2. Loading clinical notes...")
conn.execute("""
    CREATE OR REPLACE TABLE clinical_notes AS 
    SELECT * FROM read_csv_auto('clinical_notes_by_encounter.csv')
""")
notes_count = conn.execute("SELECT COUNT(*) FROM clinical_notes").fetchone()[0]
print(f"   ✓ clinical_notes: {notes_count:,} rows")

# Create comprehensive ADE analysis view
print("\n3. Creating ADE analysis view...")
conn.execute("""
    CREATE OR REPLACE VIEW ade_analysis AS
    SELECT 
        -- Patient info
        p.Id as patient_id,
        p.FIRST || ' ' || p.LAST as patient_name,
        p.BIRTHDATE,
        p.GENDER,
        p.RACE,
        p.ETHNICITY,
        
        -- Encounter info
        e.Id as encounter_id,
        e.START as encounter_start,
        e.STOP as encounter_stop,
        DATE(e.START) as encounter_date,
        e.ENCOUNTERCLASS as encounter_class,
        e.DESCRIPTION as encounter_description,
        e.REASONDESCRIPTION as encounter_reason,
        
        -- Clinical note
        cn.NOTE as clinical_note,
        
        -- Medications (aggregated)
        STRING_AGG(DISTINCT m.DESCRIPTION, '; ') as medications,
        STRING_AGG(DISTINCT m.REASONDESCRIPTION, '; ') as medication_reasons,
        
        -- Conditions (aggregated)
        STRING_AGG(DISTINCT c.DESCRIPTION, '; ') as conditions,
        
        -- Allergies (aggregated)
        STRING_AGG(DISTINCT a.DESCRIPTION, '; ') as allergies
        
    FROM patients p
    INNER JOIN encounters e ON p.Id = e.PATIENT
    LEFT JOIN clinical_notes cn ON e.Id = cn.ENCOUNTER
    LEFT JOIN medications m ON e.Id = m.ENCOUNTER
    LEFT JOIN conditions c ON e.Id = c.ENCOUNTER
    LEFT JOIN allergies a ON p.Id = a.PATIENT
    
    GROUP BY 
        p.Id, p.FIRST, p.LAST, p.BIRTHDATE, p.GENDER, p.RACE, p.ETHNICITY,
        e.Id, e.START, e.STOP, e.ENCOUNTERCLASS, e.DESCRIPTION, e.REASONDESCRIPTION,
        cn.NOTE
""")

view_count = conn.execute("SELECT COUNT(*) FROM ade_analysis").fetchone()[0]
print(f"   ✓ ade_analysis view: {view_count:,} rows")

# Create medication-focused view for ADE detection
print("\n4. Creating medication-focused ADE view...")
conn.execute("""
    CREATE OR REPLACE VIEW medication_encounters AS
    SELECT 
        p.Id as patient_id,
        p.FIRST || ' ' || p.LAST as patient_name,
        p.BIRTHDATE,
        p.GENDER,
        e.Id as encounter_id,
        DATE(e.START) as encounter_date,
        e.DESCRIPTION as encounter_type,
        e.REASONDESCRIPTION as encounter_reason,
        m.DESCRIPTION as medication,
        m.REASONDESCRIPTION as medication_reason,
        DATE(m.START) as medication_start,
        DATE(m.STOP) as medication_stop,
        cn.NOTE as clinical_note,
        c.DESCRIPTION as condition
    FROM patients p
    INNER JOIN encounters e ON p.Id = e.PATIENT
    INNER JOIN medications m ON e.Id = m.ENCOUNTER
    LEFT JOIN clinical_notes cn ON e.Id = cn.ENCOUNTER
    LEFT JOIN conditions c ON e.Id = c.ENCOUNTER
    WHERE m.DESCRIPTION IS NOT NULL
""")

med_view_count = conn.execute("SELECT COUNT(*) FROM medication_encounters").fetchone()[0]
print(f"   ✓ medication_encounters view: {med_view_count:,} rows")

# Show database statistics
print("\n=== Database Statistics ===")
stats = conn.execute("""
    SELECT 
        COUNT(DISTINCT patient_id) as total_patients,
        COUNT(DISTINCT encounter_id) as total_encounters,
        COUNT(*) as total_records,
        COUNT(CASE WHEN medications IS NOT NULL THEN 1 END) as encounters_with_meds,
        COUNT(CASE WHEN conditions IS NOT NULL THEN 1 END) as encounters_with_conditions,
        COUNT(CASE WHEN clinical_note IS NOT NULL THEN 1 END) as encounters_with_notes
    FROM ade_analysis
""").df()
print(stats)

# Show sample of ADE analysis view
print("\n=== Sample ADE Analysis Data ===")
sample = conn.execute("""
    SELECT 
        patient_name,
        encounter_date,
        encounter_reason,
        LEFT(medications, 100) as medications_sample,
        LEFT(conditions, 100) as conditions_sample,
        LEFT(clinical_note, 100) as note_sample
    FROM ade_analysis
    WHERE medications IS NOT NULL 
    AND conditions IS NOT NULL
    LIMIT 3
""").df()
print(sample)

# Identify potential ADE cases (encounters with multiple medications and conditions)
print("\n=== Potential ADE Cases ===")
ade_candidates = conn.execute("""
    SELECT 
        patient_name,
        encounter_date,
        encounter_reason,
        medications,
        conditions
    FROM ade_analysis
    WHERE medications IS NOT NULL 
    AND conditions IS NOT NULL
    AND (
        LOWER(encounter_reason) LIKE '%adverse%'
        OR LOWER(encounter_reason) LIKE '%reaction%'
        OR LOWER(encounter_reason) LIKE '%allerg%'
        OR LOWER(conditions) LIKE '%adverse%'
        OR LOWER(conditions) LIKE '%reaction%'
    )
    LIMIT 5
""").df()

if len(ade_candidates) > 0:
    print(f"Found {len(ade_candidates)} potential ADE cases:")
    print(ade_candidates)
else:
    print("No obvious ADE cases found in sample data")

# Create indexes for better query performance
print("\n5. Creating indexes...")
conn.execute("CREATE INDEX IF NOT EXISTS idx_encounters_patient ON encounters(PATIENT)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_medications_encounter ON medications(ENCOUNTER)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_conditions_encounter ON conditions(ENCOUNTER)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_clinical_notes_encounter ON clinical_notes(ENCOUNTER)")
print("   ✓ Indexes created")

# Export a sample dataset for testing
print("\n6. Exporting sample dataset...")
conn.execute("""
    COPY (
        SELECT * FROM ade_analysis 
        WHERE medications IS NOT NULL 
        LIMIT 100
    ) TO 'ade_sample.csv' (HEADER, DELIMITER ',')
""")
print("   ✓ Sample exported to ade_sample.csv")

print("\n=== Database Setup Complete ===")
print(f"Database file: {db_path}")
print(f"Tables: {len(tables) + 1} (+ clinical_notes)")
print(f"Views: 2 (ade_analysis, medication_encounters)")
print("\nYou can now query the database using:")
print("  conn = duckdb.connect('ade_database.db')")
print("  conn.execute('SELECT * FROM ade_analysis LIMIT 10').df()")

conn.close()
