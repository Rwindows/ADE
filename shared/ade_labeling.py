"""
Optimized ADE Ground Truth Labeling
Fast vectorized version for large datasets (500K+ encounters)
Uses SQL-based operations instead of Python loops
"""

import duckdb
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict
from pathlib import Path

from shared.ade_reference import (
    ADE_SNOMED_CODES,
    ADE_CONDITION_KEYWORDS,
    DRUG_ADE_PATTERNS,
    ADE_TEMPORAL_WINDOW_DAYS,
    EXCLUSION_PATTERNS
)


class OptimizedADELabeler:
    """Fast ADE labeling using SQL-based vectorized operations"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        self.db_path = db_path
        self.labeling_stats = {}
    
    def create_ground_truth_labels(self) -> pd.DataFrame:
        """
        Create ground truth ADE labels using optimized SQL queries
        Much faster than Python loops for large datasets
        """
        print("=== Creating Ground Truth ADE Labels (Optimized) ===\n")
        
        conn = duckdb.connect(self.db_path, read_only=True)
        
        # Convert reference data to SQL-compatible format
        ade_codes_list = "'" + "','".join(ADE_SNOMED_CODES.keys()) + "'"
        ade_keywords = ADE_CONDITION_KEYWORDS
        exclusion_keywords = EXCLUSION_PATTERNS
        
        print("1. Creating ADE indicators using SQL...")
        
        # Create comprehensive labeling query using SQL
        labeling_query = f"""
        WITH 
        -- Get medication counts per encounter
        med_counts AS (
            SELECT 
                ENCOUNTER as encounter_id,
                COUNT(*) as medication_count
            FROM medications
            WHERE DESCRIPTION IS NOT NULL
            GROUP BY ENCOUNTER
        ),
        
        -- Get allergy indicators
        allergy_indicators AS (
            SELECT DISTINCT
                e.Id as encounter_id,
                1 as has_allergies
            FROM encounters e
            INNER JOIN allergies a ON e.PATIENT = a.PATIENT
        ),
        
        -- Check for ADE SNOMED codes
        snomed_ades AS (
            SELECT DISTINCT
                c.ENCOUNTER as encounter_id,
                1 as has_ade_snomed
            FROM conditions c
            WHERE c.CODE IN ({ade_codes_list})
        ),
        
        -- Check for ADE text keywords
        text_ades AS (
            SELECT DISTINCT
                c.ENCOUNTER as encounter_id,
                1 as has_ade_text
            FROM conditions c
            WHERE (
                LOWER(c.DESCRIPTION) LIKE '%adverse%' OR
                LOWER(c.DESCRIPTION) LIKE '%reaction%' OR
                LOWER(c.DESCRIPTION) LIKE '%allerg%' OR
                LOWER(c.DESCRIPTION) LIKE '%toxic%' OR
                LOWER(c.DESCRIPTION) LIKE '%poisoning%'
            )
            AND NOT (
                LOWER(c.DESCRIPTION) LIKE '%medication review%' OR
                LOWER(c.DESCRIPTION) LIKE '%checkup%' OR
                LOWER(c.DESCRIPTION) LIKE '%wellness%' OR
                LOWER(c.DESCRIPTION) LIKE '%screening%'
            )
        ),
        
        -- Check for temporal relationships (condition within 30 days after medication)
        temporal_ades AS (
            SELECT DISTINCT
                c.ENCOUNTER as encounter_id,
                1 as has_temporal_relationship
            FROM conditions c
            INNER JOIN medications m ON c.ENCOUNTER = m.ENCOUNTER
            WHERE 
                c.START IS NOT NULL 
                AND m.START IS NOT NULL
                AND DATE_DIFF('day', DATE(m.START), DATE(c.START)) BETWEEN 0 AND {ADE_TEMPORAL_WINDOW_DAYS}
        ),
        
        -- Check for known drug-condition pairs (simplified - checking common patterns)
        known_pairs AS (
            SELECT DISTINCT
                m.ENCOUNTER as encounter_id,
                1 as has_known_pair
            FROM medications m
            INNER JOIN conditions c ON m.ENCOUNTER = c.ENCOUNTER
            WHERE (
                -- Warfarin + Bleeding
                (LOWER(m.DESCRIPTION) LIKE '%warfarin%' AND LOWER(c.DESCRIPTION) LIKE '%bleed%') OR
                (LOWER(m.DESCRIPTION) LIKE '%warfarin%' AND LOWER(c.DESCRIPTION) LIKE '%hemorrhage%') OR
                
                -- Antibiotics + Allergic reactions
                (LOWER(m.DESCRIPTION) LIKE '%penicillin%' AND LOWER(c.DESCRIPTION) LIKE '%allerg%') OR
                (LOWER(m.DESCRIPTION) LIKE '%amoxicillin%' AND LOWER(c.DESCRIPTION) LIKE '%rash%') OR
                
                -- NSAIDs + GI issues
                (LOWER(m.DESCRIPTION) LIKE '%ibuprofen%' AND LOWER(c.DESCRIPTION) LIKE '%ulcer%') OR
                (LOWER(m.DESCRIPTION) LIKE '%naproxen%' AND LOWER(c.DESCRIPTION) LIKE '%gastric%') OR
                
                -- Opioids + Respiratory depression
                (LOWER(m.DESCRIPTION) LIKE '%morphine%' AND LOWER(c.DESCRIPTION) LIKE '%respiratory%') OR
                (LOWER(m.DESCRIPTION) LIKE '%fentanyl%' AND LOWER(c.DESCRIPTION) LIKE '%respiratory%') OR
                
                -- Statins + Muscle problems
                (LOWER(m.DESCRIPTION) LIKE '%statin%' AND LOWER(c.DESCRIPTION) LIKE '%myopathy%') OR
                (LOWER(m.DESCRIPTION) LIKE '%atorvastatin%' AND LOWER(c.DESCRIPTION) LIKE '%rhabdomyolysis%')
            )
        ),
        
        -- Combine all indicators
        combined_indicators AS (
            SELECT 
                e.Id as encounter_id,
                e.PATIENT as patient_id,
                DATE_DIFF('year', p.BIRTHDATE, DATE(e.START)) as age,
                COALESCE(mc.medication_count, 0) as medication_count,
                COALESCE(ai.has_allergies, 0) as has_allergies,
                COALESCE(sa.has_ade_snomed, 0) as has_ade_snomed,
                COALESCE(ta.has_ade_text, 0) as has_ade_text,
                COALESCE(tr.has_temporal_relationship, 0) as has_temporal_relationship,
                COALESCE(kp.has_known_pair, 0) as has_known_pair
            FROM encounters e
            INNER JOIN patients p ON e.PATIENT = p.Id
            LEFT JOIN med_counts mc ON e.Id = mc.encounter_id
            LEFT JOIN allergy_indicators ai ON e.Id = ai.encounter_id
            LEFT JOIN snomed_ades sa ON e.Id = sa.encounter_id
            LEFT JOIN text_ades ta ON e.Id = ta.encounter_id
            LEFT JOIN temporal_ades tr ON e.Id = tr.encounter_id
            LEFT JOIN known_pairs kp ON e.Id = kp.encounter_id
        )
        
        -- Final labeling logic
        SELECT 
            encounter_id,
            patient_id,
            age,
            medication_count,
            has_allergies,
            has_ade_snomed,
            has_ade_text,
            has_temporal_relationship,
            has_known_pair,
            
            -- Calculate risk score
            (
                has_ade_snomed * 0.40 +
                has_known_pair * 0.30 +
                has_ade_text * 0.20 +
                has_temporal_relationship * 0.15 +
                has_allergies * 0.10 +
                CASE WHEN medication_count >= 5 THEN 0.10 ELSE 0 END +
                CASE WHEN age >= 65 THEN 0.05 ELSE 0 END
            ) as ade_risk_score,
            
            -- Determine ADE label
            CASE
                -- Strong indicators
                WHEN has_ade_snomed = 1 OR has_ade_text = 1 OR has_known_pair = 1 THEN 1
                -- Moderate indicators
                WHEN has_temporal_relationship = 1 AND (medication_count >= 3 OR has_allergies = 1) THEN 1
                -- Risk-based
                WHEN (
                    has_ade_snomed * 0.40 +
                    has_known_pair * 0.30 +
                    has_ade_text * 0.20 +
                    has_temporal_relationship * 0.15 +
                    has_allergies * 0.10 +
                    CASE WHEN medication_count >= 5 THEN 0.10 ELSE 0 END +
                    CASE WHEN age >= 65 THEN 0.05 ELSE 0 END
                ) >= 0.15 THEN 1
                ELSE 0
            END as has_ade
            
        FROM combined_indicators
        """
        
        print("   Executing optimized labeling query...")
        labels_df = conn.execute(labeling_query).df()
        
        conn.close()
        
        # Calculate statistics
        total_encounters = len(labels_df)
        ade_count = labels_df['has_ade'].sum()
        ade_percentage = (ade_count / total_encounters) * 100
        
        self.labeling_stats = {
            'total_encounters': total_encounters,
            'ade_count': int(ade_count),
            'non_ade_count': int(total_encounters - ade_count),
            'ade_percentage': ade_percentage,
            'snomed_based': int(labels_df['has_ade_snomed'].sum()),
            'text_based': int(labels_df['has_ade_text'].sum()),
            'known_pair_based': int(labels_df['has_known_pair'].sum()),
            'temporal_based': int(labels_df['has_temporal_relationship'].sum())
        }
        
        print(f"\n=== Labeling Complete ===")
        print(f"Total encounters: {total_encounters:,}")
        print(f"ADE cases: {ade_count:,} ({ade_percentage:.1f}%)")
        print(f"Non-ADE cases: {total_encounters - ade_count:,} ({100-ade_percentage:.1f}%)")
        print(f"\nADE Detection Methods:")
        print(f"  SNOMED code match: {self.labeling_stats['snomed_based']:,}")
        print(f"  Text keyword match: {self.labeling_stats['text_based']:,}")
        print(f"  Known drug-condition pair: {self.labeling_stats['known_pair_based']:,}")
        print(f"  Temporal relationship: {self.labeling_stats['temporal_based']:,}")
        
        return labels_df
    
    def save_labels(self, labels_df: pd.DataFrame, output_path: str = "data/ade_ground_truth_labels.csv"):
        """Save labels to CSV file"""
        labels_df.to_csv(output_path, index=False)
        print(f"\nLabels saved to: {output_path}")
    
    def store_labels_in_db(self, labels_df: pd.DataFrame):
        """Store labels in database for easy access"""
        conn = duckdb.connect(self.db_path)
        
        # Create table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ade_ground_truth (
                encounter_id VARCHAR PRIMARY KEY,
                patient_id VARCHAR,
                has_ade INTEGER,
                ade_risk_score DOUBLE,
                has_ade_snomed BOOLEAN,
                has_ade_text BOOLEAN,
                has_known_pair BOOLEAN,
                has_temporal_relationship BOOLEAN,
                medication_count INTEGER,
                age INTEGER,
                has_allergies INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Clear existing data
        conn.execute("DELETE FROM ade_ground_truth")
        
        # Insert new labels
        conn.execute("""
            INSERT INTO ade_ground_truth 
            SELECT 
                encounter_id, patient_id, has_ade, ade_risk_score,
                has_ade_snomed, has_ade_text, has_known_pair, 
                has_temporal_relationship, medication_count, age, has_allergies,
                CURRENT_TIMESTAMP
            FROM labels_df
        """)
        
        count = conn.execute("SELECT COUNT(*) FROM ade_ground_truth").fetchone()[0]
        conn.close()
        
        print(f"Stored {count:,} labels in database table 'ade_ground_truth'")
    
    def get_stats(self) -> Dict:
        """Get labeling statistics"""
        return self.labeling_stats


def create_ade_labels_fast(
    db_path: str = "data/ade_database.db",
    save_to_file: bool = True,
    save_to_db: bool = True
) -> pd.DataFrame:
    """
    Fast ADE label creation for large datasets
    
    Args:
        db_path: Path to database
        save_to_file: Save labels to CSV
        save_to_db: Store labels in database
    
    Returns:
        DataFrame with labels
    """
    labeler = OptimizedADELabeler(db_path)
    labels_df = labeler.create_ground_truth_labels()
    
    if save_to_file:
        labeler.save_labels(labels_df)
    
    if save_to_db:
        labeler.store_labels_in_db(labels_df)
    
    return labels_df


if __name__ == "__main__":
    # Create labels
    labels = create_ade_labels_fast()
    
    print("\n=== Sample Labels ===")
    print(labels.head(10))
    
    print("\n=== Label Distribution ===")
    print(labels['has_ade'].value_counts())
