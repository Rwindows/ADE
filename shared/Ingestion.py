#!/usr/bin/env python3
"""
Clinical Notes Ingestion Script
Converts Synthea text files to encounter-level CSV for ADE detection
"""

import csv
import glob
import re
import os
import duckdb
from pathlib import Path

print("=== Clinical Notes Ingestion ===")
print("Loading encounters data...")

# Connect to DuckDB and load encounters
conn = duckdb.connect(':memory:')
enc_df = conn.execute("""
    SELECT 
        Id as ENCOUNTER,
        PATIENT,
        DATE(START) as ENCOUNTER_DATE
    FROM read_csv_auto('Data/output/csv/encounters.csv')
""").df()

print(f"Loaded {len(enc_df)} encounters")

# Load patients to get UUID mapping
patients_df = conn.execute("""
    SELECT 
        Id as PATIENT_ID,
        FIRST,
        LAST
    FROM read_csv_auto('Data/output/csv/patients.csv')
""").df()

print(f"Loaded {len(patients_df)} patients")

def find_encounter_id(patient_id, enc_date):
    """Find encounter ID by matching patient and date."""
    matches = enc_df[
        (enc_df['PATIENT'] == patient_id) & 
        (enc_df['ENCOUNTER_DATE'] == enc_date)
    ]
    if not matches.empty:
        return matches.iloc[0]['ENCOUNTER']
    return ''

def extract_patient_id_from_filename(filename):
    """Extract patient UUID from filename."""
    # Filename format: FirstName_LastName_UUID.txt
    match = re.search(r'([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})', filename)
    if match:
        return match.group(1)
    return None

# Process text files
text_files = glob.glob('Data/output/text/*.txt')
print(f"\nFound {len(text_files)} text files to process")

output_file = 'clinical_notes_by_encounter.csv'
with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['PATIENT', 'ENCOUNTER', 'NOTE'])
    
    processed_count = 0
    encounter_count = 0
    
    for path in text_files:
        filename = os.path.basename(path)
        patient_id = extract_patient_id_from_filename(filename)
        
        if not patient_id:
            print(f"Warning: Could not extract patient ID from {filename}")
            continue
        
        with open(path, 'r', encoding='utf-8') as fh:
            content = fh.read()
        
        # Split by encounter lines (lines starting with YYYY-MM-DD)
        lines = content.split('\n')
        
        # Find all encounter date lines
        encounter_lines = []
        for i, line in enumerate(lines):
            if re.match(r'^\d{4}-\d{2}-\d{2}', line):
                encounter_lines.append((i, line))
        
        # Extract text for each encounter
        for idx, (line_num, enc_line) in enumerate(encounter_lines):
            # Extract date from encounter line
            date_match = re.match(r'^(\d{4}-\d{2}-\d{2})', enc_line)
            if not date_match:
                continue
            
            enc_date = date_match.group(1)
            
            # The note is just the encounter line itself (single line format)
            note_text = enc_line.strip()
            
            # Find matching encounter ID
            encounter_id = find_encounter_id(patient_id, enc_date)
            
            if encounter_id:
                writer.writerow([patient_id, encounter_id, note_text])
                encounter_count += 1
            else:
                # Still write the row but with empty encounter ID
                writer.writerow([patient_id, '', note_text])
                encounter_count += 1
        
        processed_count += 1
        if processed_count % 10 == 0:
            print(f"Processed {processed_count}/{len(text_files)} files...")

print(f"\n=== Ingestion Complete ===")
print(f"Processed {processed_count} patient files")
print(f"Extracted {encounter_count} encounter notes")
print(f"Output: {output_file}")

# Show sample of output
print("\n=== Sample Output ===")
sample_df = conn.execute(f"""
    SELECT * 
    FROM read_csv_auto('{output_file}')
    LIMIT 5
""").df()
print(sample_df)

# Show statistics
print("\n=== Statistics ===")
stats = conn.execute(f"""
    SELECT 
        COUNT(*) as total_notes,
        COUNT(DISTINCT PATIENT) as unique_patients,
        COUNT(CASE WHEN ENCOUNTER != '' THEN 1 END) as matched_encounters,
        COUNT(CASE WHEN ENCOUNTER = '' THEN 1 END) as unmatched_encounters
    FROM read_csv_auto('{output_file}')
""").df()
print(stats)

conn.close()
