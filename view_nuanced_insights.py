#!/usr/bin/env python3
"""
View Nuanced Insights from LLM Analysis
Queries the database to show clinical insights, drug interactions, and temporal analysis
"""

import duckdb
import json
from datetime import datetime

def connect_db():
    """Connect to the ADE database"""
    return duckdb.connect('data/ade_database.db', read_only=True)

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def view_high_confidence_ades():
    """View high confidence ADE cases with full reasoning"""
    conn = connect_db()
    
    print_section("HIGH CONFIDENCE ADE CASES (≥75%)")
    
    results = conn.execute("""
        SELECT 
            encounter_id,
            patient_id,
            CAST(confidence AS DOUBLE) as confidence,
            clinical_summary,
            ade_explanation,
            nuanced_insights,
            recommendations
        FROM llm_analysis_results
        WHERE ade_detected = true 
          AND CAST(confidence AS DOUBLE) >= 75
        ORDER BY CAST(confidence AS DOUBLE) DESC
        LIMIT 10
    """).fetchall()
    
    for idx, row in enumerate(results, 1):
        enc_id, pat_id, conf, summary, explanation, insights, recs = row
        print(f"\n{idx}. Encounter: {enc_id[:30]}...")
        print(f"   Patient: {pat_id}")
        print(f"   Confidence: {conf:.1f}%")
        print(f"\n   Clinical Summary:")
        print(f"   {summary}")
        print(f"\n   ADE Explanation:")
        print(f"   {explanation}")
        
        if insights and insights != '[]':
            print(f"\n   Nuanced Insights:")
            try:
                insight_list = json.loads(insights)
                for insight in insight_list[:2]:
                    print(f"   • {insight}")
            except:
                pass
        
        if recs and recs != '[]':
            print(f"\n   Recommendations:")
            try:
                rec_list = json.loads(recs)
                for rec in rec_list[:2]:
                    print(f"   • {rec}")
            except:
                pass
        print()
    
    conn.close()

def view_drug_interactions():
    """View drug interactions identified by LLM"""
    conn = connect_db()
    
    print_section("DRUG INTERACTIONS IDENTIFIED")
    
    results = conn.execute("""
        SELECT 
            encounter_id,
            patient_id,
            ade_detected,
            CAST(confidence AS DOUBLE) as confidence,
            drug_interactions
        FROM llm_analysis_results
        WHERE drug_interactions IS NOT NULL 
          AND drug_interactions != '[]'
        ORDER BY CAST(confidence AS DOUBLE) DESC
        LIMIT 10
    """).fetchall()
    
    for idx, row in enumerate(results, 1):
        enc_id, pat_id, ade, conf, interactions = row
        print(f"\n{idx}. Encounter: {enc_id[:30]}...")
        print(f"   Patient: {pat_id}")
        print(f"   ADE Detected: {'Yes' if ade else 'No'}")
        print(f"   Confidence: {conf:.1f}%")
        
        if interactions and interactions != '[]':
            try:
                interaction_list = json.loads(interactions)
                print(f"\n   Interactions:")
                for interaction in interaction_list[:3]:
                    drug1 = interaction.get('drug_1', 'Unknown')
                    drug2 = interaction.get('drug_2', 'Unknown')
                    risk = interaction.get('risk_level', 'Unknown')
                    significance = interaction.get('clinical_significance', '')
                    print(f"   • {drug1} + {drug2}")
                    print(f"     Risk: {risk}")
                    if significance:
                        print(f"     Significance: {significance[:60]}...")
            except:
                pass
        print()
    
    conn.close()

def view_temporal_analysis():
    """View temporal relationships analysis"""
    conn = connect_db()
    
    print_section("TEMPORAL RELATIONSHIP ANALYSIS")
    
    results = conn.execute("""
        SELECT 
            encounter_id,
            patient_id,
            ade_detected,
            CAST(confidence AS DOUBLE) as confidence,
            ade_explanation
        FROM llm_analysis_results
        WHERE ade_explanation IS NOT NULL 
          AND ade_explanation != ''
        ORDER BY CAST(confidence AS DOUBLE) DESC
        LIMIT 10
    """).fetchall()
    
    for idx, row in enumerate(results, 1):
        enc_id, pat_id, ade, conf, explanation = row
        print(f"\n{idx}. Encounter: {enc_id[:30]}...")
        print(f"   Patient: {pat_id}")
        print(f"   ADE Detected: {'Yes' if ade else 'No'}")
        print(f"   Confidence: {conf:.1f}%")
        if explanation:
            print(f"\n   Explanation:")
            print(f"   {explanation[:200]}...")
        print()
    
    conn.close()

def view_contextual_factors():
    """View contextual factors considered by LLM"""
    conn = connect_db()
    
    print_section("CONTEXTUAL FACTORS ANALYSIS")
    
    results = conn.execute("""
        SELECT 
            encounter_id,
            patient_id,
            ade_detected,
            CAST(confidence AS DOUBLE) as confidence,
            clinical_summary
        FROM llm_analysis_results
        WHERE clinical_summary IS NOT NULL 
          AND clinical_summary != ''
        ORDER BY CAST(confidence AS DOUBLE) DESC
        LIMIT 10
    """).fetchall()
    
    for idx, row in enumerate(results, 1):
        enc_id, pat_id, ade, conf, summary = row
        print(f"\n{idx}. Encounter: {enc_id[:30]}...")
        print(f"   Patient: {pat_id}")
        print(f"   ADE Detected: {'Yes' if ade else 'No'}")
        print(f"   Confidence: {conf:.1f}%")
        print(f"\n   Clinical Summary:")
        print(f"   {summary[:200]}...")
        print()
    
    conn.close()

def view_summary_statistics():
    """View summary statistics of LLM analysis"""
    conn = connect_db()
    
    print_section("LLM ANALYSIS SUMMARY STATISTICS")
    
    stats = conn.execute("""
        SELECT 
            COUNT(*) as total_encounters,
            SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) as ade_detected_count,
            ROUND(100.0 * SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) / COUNT(*), 2) as ade_detection_rate,
            ROUND(AVG(CAST(confidence AS DOUBLE)), 2) as avg_confidence,
            CAST(MAX(confidence) AS DOUBLE) as max_confidence,
            CAST(MIN(confidence) AS DOUBLE) as min_confidence,
            SUM(CASE WHEN CAST(confidence AS DOUBLE) >= 75 THEN 1 ELSE 0 END) as high_confidence_count
        FROM llm_analysis_results
    """).fetchone()
    
    total, ade_count, ade_rate, avg_conf, max_conf, min_conf, high_conf = stats
    
    print(f"Total Encounters Analyzed: {total}")
    print(f"ADEs Detected: {ade_count} ({ade_rate}%)")
    print(f"High Confidence Detections (≥75%): {high_conf}")
    print(f"\nConfidence Scores:")
    print(f"  Average: {avg_conf}%")
    print(f"  Maximum: {max_conf}%")
    print(f"  Minimum: {min_conf}%")
    
    conn.close()

def view_high_risk_drugs():
    """View high-risk drugs identified by LLM"""
    conn = connect_db()
    
    print_section("HIGH-RISK DRUGS IDENTIFIED")
    
    results = conn.execute("""
        SELECT 
            json_extract_string(adverse_events, '$[0].suspected_drug') as drug,
            COUNT(*) as ade_count
        FROM llm_analysis_results
        WHERE ade_detected = true 
          AND adverse_events IS NOT NULL 
          AND adverse_events != '[]'
        GROUP BY json_extract_string(adverse_events, '$[0].suspected_drug')
        ORDER BY ade_count DESC
        LIMIT 15
    """).fetchall()
    
    print(f"{'Drug':<50} {'ADE Count':<15}")
    print("-" * 65)
    
    for drug, count in results:
        if drug:
            print(f"{drug:<50} {count:<15}")
    
    conn.close()

def main():
    """Run all inspection queries"""
    print("\n" + "="*70)
    print("  LLM NUANCED INSIGHTS INSPECTION")
    print("="*70)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        view_summary_statistics()
        view_high_confidence_ades()
        view_drug_interactions()
        view_temporal_analysis()
        view_contextual_factors()
        view_high_risk_drugs()
        
        print("\n" + "="*70)
        print("  INSPECTION COMPLETE")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}\n")

if __name__ == "__main__":
    main()
