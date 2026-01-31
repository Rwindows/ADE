-- ============================================================
-- SQL Queries to Inspect Nuanced Insights from LLM Analysis
-- ============================================================

-- 1. View all nuanced insights with ADE details
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    nuanced_insights,
    clinical_summary,
    ade_explanation
FROM llm_analysis_results
WHERE nuanced_insights IS NOT NULL 
  AND nuanced_insights != '[]'
ORDER BY confidence DESC
LIMIT 20;

-- ============================================================

-- 2. Extract and count nuanced insights (unnest JSON array)
SELECT 
    encounter_id,
    ade_detected,
    confidence,
    json_extract_string(nuanced_insights, '$[0]') as insight_1,
    json_extract_string(nuanced_insights, '$[1]') as insight_2,
    json_extract_string(nuanced_insights, '$[2]') as insight_3
FROM llm_analysis_results
WHERE nuanced_insights IS NOT NULL 
  AND nuanced_insights != '[]'
ORDER BY confidence DESC
LIMIT 15;

-- ============================================================

-- 3. View drug interactions identified by LLM
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    drug_interactions,
    clinical_summary
FROM llm_analysis_results
WHERE drug_interactions IS NOT NULL 
  AND drug_interactions != '[]'
ORDER BY confidence DESC
LIMIT 20;

-- ============================================================

-- 4. View temporal relationships analysis
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    temporal_relationships,
    ade_explanation
FROM llm_analysis_results
WHERE temporal_relationships IS NOT NULL 
  AND temporal_relationships != ''
ORDER BY confidence DESC
LIMIT 15;

-- ============================================================

-- 5. View contextual factors considered by LLM
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    contextual_factors,
    clinical_summary
FROM llm_analysis_results
WHERE contextual_factors IS NOT NULL 
  AND contextual_factors != ''
ORDER BY confidence DESC
LIMIT 15;

-- ============================================================

-- 6. High confidence ADE cases with full reasoning
SELECT 
    encounter_id,
    patient_id,
    confidence,
    clinical_summary,
    ade_explanation,
    nuanced_insights,
    recommendations
FROM llm_analysis_results
WHERE ade_detected = true 
  AND confidence >= 75
ORDER BY confidence DESC
LIMIT 20;

-- ============================================================

-- 7. Cases where LLM detected ADE but with lower confidence
SELECT 
    encounter_id,
    patient_id,
    confidence,
    ade_detected,
    clinical_summary,
    ade_explanation,
    nuanced_insights
FROM llm_analysis_results
WHERE ade_detected = true 
  AND confidence < 75
ORDER BY confidence ASC
LIMIT 15;

-- ============================================================

-- 8. Summary statistics of LLM analysis
SELECT 
    COUNT(*) as total_encounters,
    SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) as ade_detected_count,
    ROUND(100.0 * SUM(CASE WHEN ade_detected THEN 1 ELSE 0 END) / COUNT(*), 2) as ade_detection_rate,
    ROUND(AVG(confidence), 2) as avg_confidence,
    MAX(confidence) as max_confidence,
    MIN(confidence) as min_confidence,
    SUM(CASE WHEN confidence >= 75 THEN 1 ELSE 0 END) as high_confidence_count
FROM llm_analysis_results;

-- ============================================================

-- 9. Most common adverse events detected
SELECT 
    json_extract_string(adverse_events, '$[0].event_description') as event_description,
    COUNT(*) as frequency
FROM llm_analysis_results
WHERE adverse_events IS NOT NULL 
  AND adverse_events != '[]'
GROUP BY json_extract_string(adverse_events, '$[0].event_description')
ORDER BY frequency DESC
LIMIT 15;

-- ============================================================

-- 10. High-risk drugs identified by LLM
SELECT 
    json_extract_string(adverse_events, '$[0].suspected_drug') as drug,
    COUNT(*) as ade_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM llm_analysis_results WHERE ade_detected), 2) as percentage_of_ades
FROM llm_analysis_results
WHERE ade_detected = true 
  AND adverse_events IS NOT NULL 
  AND adverse_events != '[]'
GROUP BY json_extract_string(adverse_events, '$[0].suspected_drug')
ORDER BY ade_count DESC
LIMIT 15;

-- ============================================================

-- 11. Nuanced insights that mention specific clinical concepts
SELECT 
    encounter_id,
    patient_id,
    confidence,
    nuanced_insights
FROM llm_analysis_results
WHERE nuanced_insights LIKE '%risk%' 
   OR nuanced_insights LIKE '%interaction%'
   OR nuanced_insights LIKE '%contraindication%'
   OR nuanced_insights LIKE '%monitoring%'
ORDER BY confidence DESC
LIMIT 20;

-- ============================================================

-- 12. Cases with detailed recommendations
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    clinical_summary,
    recommendations
FROM llm_analysis_results
WHERE recommendations IS NOT NULL 
  AND recommendations != '[]'
ORDER BY confidence DESC
LIMIT 15;

-- ============================================================

-- 13. Comparison: LLM insights vs LR predictions
SELECT 
    llm.encounter_id,
    llm.patient_id,
    llm.ade_detected as llm_ade,
    llm.confidence as llm_confidence,
    llm.nuanced_insights,
    lr.accuracy,
    lr.precision_score,
    lr.recall_score
FROM llm_analysis_results llm
LEFT JOIN lr_analysis_results lr ON 1=1
WHERE llm.ade_detected = true
ORDER BY llm.confidence DESC
LIMIT 20;

-- ============================================================

-- 14. Extract severity levels of detected ADEs
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    json_extract_string(adverse_events, '$[0].severity') as severity,
    json_extract_string(adverse_events, '$[0].event_description') as event,
    json_extract_string(adverse_events, '$[0].mechanism') as mechanism
FROM llm_analysis_results
WHERE ade_detected = true
ORDER BY confidence DESC
LIMIT 20;

-- ============================================================

-- 15. Count of nuanced insights per encounter
SELECT 
    encounter_id,
    patient_id,
    ade_detected,
    confidence,
    json_array_length(nuanced_insights) as insight_count,
    nuanced_insights
FROM llm_analysis_results
WHERE json_array_length(nuanced_insights) > 0
ORDER BY insight_count DESC, confidence DESC
LIMIT 15;
