
query_evaluation_datos_por_percentil = '''
drop table if exists evaluation_datos_por_percentil;
create temp table evaluation_datos_por_percentil as
WITH cohort_sizes AS (
    SELECT 
        model_id,
        as_of_date,
        min(as_of_date) as evaluation_start_time,
        max(as_of_date) as evaluation_end_time,
        sum(label_value) as total_positive_labels,
        sum(case when label_value is not null then 1 else 0 end) as num_labeled_examples,
        COUNT(*) AS total_cohorte
    FROM 
        custom_evaluation.auxiliar_temporal_prediction2   
    GROUP BY 
        model_id, as_of_date
)
SELECT 
    p.parameter_value AS parameter_value,
    c.model_id,
    as_of_date,
    c.evaluation_start_time,
    c.evaluation_end_time,
    c.total_positive_labels,
    c.total_cohorte,
    num_labeled_examples,
    {num_below_param_value} AS data_below_param_value
FROM 
    evaluation_parameter_value p
CROSS JOIN 
    cohort_sizes c
ORDER BY 
    c.model_id, c.evaluation_start_time, p.parameter_value;
'''
                    
                       
query_shuffle = '''
DROP TABLE IF EXISTS shuffled_results;
create TEMP table shuffled_results as with
top_k_reults_with_shuffle as (
select 
    tkr.*,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY rank_pct_no_ties) as shuffle_rank_between_ties_1,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 1) as shuffle_rank_between_ties_2,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 2) as shuffle_rank_between_ties_3,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 3) as shuffle_rank_between_ties_4,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 4) as shuffle_rank_between_ties_5,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 5) as shuffle_rank_between_ties_6,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 6) as shuffle_rank_between_ties_7,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 7) as shuffle_rank_between_ties_8,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 8) as shuffle_rank_between_ties_9,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date, rank_abs_with_ties  ORDER BY RANDOM() + 9) as shuffle_rank_between_ties_10
from custom_evaluation.auxiliar_temporal_prediction2 as tkr
)
select
    tkf.entity_id,
    tkf.model_id,
    tkf.as_of_date,
    tkf.comes_from,
    tkf.goes_to,
    tkf.label_value,
    tkf.score,
    tkf.otra_finalizacion,
    rank_pct_with_ties,
    rank_pct_no_ties,
    rank_abs_with_ties,
    tkf.shuffle_rank_between_ties_1 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_1,
    tkf.shuffle_rank_between_ties_2 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_2,
    tkf.shuffle_rank_between_ties_3 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_3,
    tkf.shuffle_rank_between_ties_4 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_4,
    tkf.shuffle_rank_between_ties_5 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_5,
    tkf.shuffle_rank_between_ties_6 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_6,
    tkf.shuffle_rank_between_ties_7 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_7,
    tkf.shuffle_rank_between_ties_8 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_8,
    tkf.shuffle_rank_between_ties_9 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_9,
    tkf.shuffle_rank_between_ties_10 + tkf.rank_abs_with_ties -1 as final_shuffle_rank_10,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date ORDER BY score desc, label_value asc) as shuffle_worst_rank,
    ROW_NUMBER() OVER (PARTITION BY  model_id, as_of_date ORDER BY score desc, label_value desc) as shuffle_best_rank
from top_k_reults_with_shuffle as tkf;

'''   

query_acummulated_shuffles = '''
DROP TABLE IF EXISTS accumulated_shuffle_results;
CREATE TEMP TABLE accumulated_shuffle_results AS
SELECT
    model_id,
    as_of_date,
	--
    final_shuffle_rank_1 AS rank_1,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_1
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_1,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_1
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_1,
	--
    final_shuffle_rank_2 AS rank_2,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_2
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_2,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_2
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_2,
	--
    final_shuffle_rank_3 AS rank_3,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_3
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_3,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_3
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_3,
	--
    final_shuffle_rank_4 AS rank_4,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_4
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_4,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_4
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_4,
	--
    final_shuffle_rank_5 AS rank_5,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_5
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_5,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_5
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_5,
	--
    final_shuffle_rank_6 AS rank_6,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_6
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_6,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_6
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_6,
	--
    final_shuffle_rank_7 AS rank_7,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_7
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_7,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_7
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_7,
	--
    final_shuffle_rank_8 AS rank_8,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_8
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_8,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_8
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_8,
	--
    final_shuffle_rank_9 AS rank_9,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_9
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_9,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_9
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_9,
	--
    final_shuffle_rank_10 AS rank_10,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_10
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_10,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY final_shuffle_rank_10
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_10,
    --
    shuffle_worst_rank AS worst_rank,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY shuffle_worst_rank
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_worst,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY shuffle_worst_rank
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_worst,
    --
    shuffle_best_rank AS best_rank,
    SUM(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY shuffle_best_rank
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_positive_labels_best,
    COUNT(label_value) OVER (
        PARTITION BY model_id, as_of_date 
        ORDER BY shuffle_best_rank
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS accumulated_total_observations_best
FROM shuffled_results;
'''





query_union_of_random_shuffles = '''
drop table if exists union_of_shuffles;
CREATE TEMP TABLE union_of_shuffles AS
SELECT
    dp.model_id,
    dp.as_of_date,
    dp.parameter_value,
    dp.data_below_param_value,
    gs.shuffle,
    CASE gs.shuffle
        WHEN 1  THEN acc.accumulated_positive_labels_1
        WHEN 2  THEN acc.accumulated_positive_labels_2
        WHEN 3  THEN acc.accumulated_positive_labels_3
        WHEN 4  THEN acc.accumulated_positive_labels_4
        WHEN 5  THEN acc.accumulated_positive_labels_5
        WHEN 6  THEN acc.accumulated_positive_labels_6
        WHEN 7  THEN acc.accumulated_positive_labels_7
        WHEN 8  THEN acc.accumulated_positive_labels_8
        WHEN 9  THEN acc.accumulated_positive_labels_9
        WHEN 10 THEN acc.accumulated_positive_labels_10
    END AS positive_labels,
    CASE gs.shuffle
        WHEN 1  THEN acc.accumulated_total_observations_1
        WHEN 2  THEN acc.accumulated_total_observations_2
        WHEN 3  THEN acc.accumulated_total_observations_3
        WHEN 4  THEN acc.accumulated_total_observations_4
        WHEN 5  THEN acc.accumulated_total_observations_5
        WHEN 6  THEN acc.accumulated_total_observations_6
        WHEN 7  THEN acc.accumulated_total_observations_7
        WHEN 8  THEN acc.accumulated_total_observations_8
        WHEN 9  THEN acc.accumulated_total_observations_9
        WHEN 10 THEN acc.accumulated_total_observations_10
    END AS total_observations,
    CASE gs.shuffle
        WHEN 1  THEN acc.accumulated_positive_labels_1::float / NULLIF(acc.accumulated_total_observations_1, 0)
        WHEN 2  THEN acc.accumulated_positive_labels_2::float / NULLIF(acc.accumulated_total_observations_2, 0)
        WHEN 3  THEN acc.accumulated_positive_labels_3::float / NULLIF(acc.accumulated_total_observations_3, 0)
        WHEN 4  THEN acc.accumulated_positive_labels_4::float / NULLIF(acc.accumulated_total_observations_4, 0)
        WHEN 5  THEN acc.accumulated_positive_labels_5::float / NULLIF(acc.accumulated_total_observations_5, 0)
        WHEN 6  THEN acc.accumulated_positive_labels_6::float / NULLIF(acc.accumulated_total_observations_6, 0)
        WHEN 7  THEN acc.accumulated_positive_labels_7::float / NULLIF(acc.accumulated_total_observations_7, 0)
        WHEN 8  THEN acc.accumulated_positive_labels_8::float / NULLIF(acc.accumulated_total_observations_8, 0)
        WHEN 9  THEN acc.accumulated_positive_labels_9::float / NULLIF(acc.accumulated_total_observations_9, 0)
        WHEN 10 THEN acc.accumulated_positive_labels_10::float / NULLIF(acc.accumulated_total_observations_10, 0)
    END AS precision,
    CASE gs.shuffle
        WHEN 1  THEN acc.accumulated_positive_labels_1::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 2  THEN acc.accumulated_positive_labels_2::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 3  THEN acc.accumulated_positive_labels_3::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 4  THEN acc.accumulated_positive_labels_4::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 5  THEN acc.accumulated_positive_labels_5::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 6  THEN acc.accumulated_positive_labels_6::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 7  THEN acc.accumulated_positive_labels_7::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 8  THEN acc.accumulated_positive_labels_8::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 9  THEN acc.accumulated_positive_labels_9::float / NULLIF(dp.total_positive_labels, 0)
        WHEN 10 THEN acc.accumulated_positive_labels_10::float / NULLIF(dp.total_positive_labels, 0)
    END AS recall
FROM evaluation_datos_por_percentil dp
JOIN accumulated_shuffle_results acc
  ON dp.model_id = acc.model_id
 AND dp.as_of_date = acc.as_of_date
JOIN LATERAL generate_series(1, 10) AS gs(shuffle)
  ON dp.data_below_param_value = CASE gs.shuffle
        WHEN 1  THEN acc.rank_1
        WHEN 2  THEN acc.rank_2
        WHEN 3  THEN acc.rank_3
        WHEN 4  THEN acc.rank_4
        WHEN 5  THEN acc.rank_5
        WHEN 6  THEN acc.rank_6
        WHEN 7  THEN acc.rank_7
        WHEN 8  THEN acc.rank_8
        WHEN 9  THEN acc.rank_9
        WHEN 10 THEN acc.rank_10
    END;
'''







query_for_special_shuffles = '''
drop table if exists best_shuffles;
CREATE TEMP TABLE best_shuffles AS
SELECT
    dp.model_id,
    dp.as_of_date,
    dp.evaluation_start_time,
    dp.evaluation_end_time,
    dp.total_cohorte,
    dp.total_positive_labels,
    dp.parameter_value,
    dp.num_labeled_examples, 
    dp.data_below_param_value,
    'best' AS shuffle_type,
    acc.accumulated_positive_labels_best AS positive_labels,
    acc.accumulated_total_observations_best AS total_observations,
    acc.accumulated_positive_labels_best::float / NULLIF(acc.accumulated_total_observations_best, 0) AS precision,
    acc.accumulated_positive_labels_best::float / NULLIF(dp.total_positive_labels, 0) AS recall
FROM evaluation_datos_por_percentil dp
JOIN accumulated_shuffle_results acc
  ON dp.model_id = acc.model_id
 AND dp.as_of_date = acc.as_of_date
 AND dp.data_below_param_value = acc.best_rank;
--
drop table if exists worst_shuffles;
CREATE TEMP TABLE worst_shuffles AS
SELECT
    dp.model_id,
    dp.as_of_date,
    dp.evaluation_start_time,
    dp.evaluation_end_time,
    dp.total_cohorte,
    dp.total_positive_labels,
    dp.parameter_value,
    dp.num_labeled_examples, 
    dp.data_below_param_value,
    'worst' AS shuffle_type,
    acc.accumulated_positive_labels_worst AS positive_labels,
    acc.accumulated_total_observations_worst AS total_observations,
    acc.accumulated_positive_labels_worst::float / NULLIF(acc.accumulated_total_observations_worst, 0) AS precision,
    acc.accumulated_positive_labels_worst::float / NULLIF(dp.total_positive_labels, 0) AS recall
FROM evaluation_datos_por_percentil dp
JOIN accumulated_shuffle_results acc
  ON dp.model_id = acc.model_id
 AND dp.as_of_date = acc.as_of_date
 AND dp.data_below_param_value = acc.worst_rank;
'''


query_results_for_random_shuffle = '''
drop table if exists results_from_random_shuffles;
CREATE TEMP TABLE results_from_random_shuffles AS
SELECT
    sp.model_id,
    sp.as_of_date,
    sp.parameter_value,
    max(sp.data_below_param_value) AS num_labeled_above_threshold,
	--
    -- Promedio de precisión estocástica
    AVG(sp.precision) AS precision_stoc_val,
	--
    -- Suma de cuadrados de la precisión
    sqrt(GREATEST(var_samp(sp.precision), 0.0)) as std_prec,
    --
    -- Promedio de recall estocástico (ya viene precalculado)
    AVG(sp.recall) AS recall_stoc_val,
	--
    -- Suma de cuadrados del recall
    sqrt(GREATEST(var_samp(sp.recall), 0.0)) as std_recall
	--
FROM union_of_shuffles sp
GROUP BY
    sp.model_id,
    sp.as_of_date,
    sp.parameter_value;
'''

query_results_for_special_suffles = '''
drop table if exists results_of_best_shuffles;
CREATE TEMP TABLE results_of_best_shuffles AS
SELECT
    sp.model_id,
    as_of_date,
    parameter_value,
    min(total_cohorte) as total_cohorte,
    min(total_positive_labels) as total_positive_labels,
    min(data_below_param_value) AS num_labeled_above_threshold,
    min(num_labeled_examples) as num_labeled_examples,
    min(evaluation_start_time) as evaluation_start_time,
    min(evaluation_end_time) as evaluation_end_time,
	--
    -- Promedio de precisión estocástica
    AVG(sp.precision) AS precision_stoc_val,
	--
    -- Promedio de recall estocástico (ya viene precalculado)
    AVG(sp.recall) AS recall_stoc_val
	--
FROM best_shuffles sp
GROUP BY
    sp.model_id,
    sp.as_of_date,
    sp.parameter_value;

drop table if exists results_of_worst_shuffles;
CREATE TEMP TABLE results_of_worst_shuffles AS
SELECT
    sp.model_id,
    as_of_date,
    parameter_value,
    min(total_cohorte) as total_cohorte,
    min(total_positive_labels) as total_positive_labels,
    min(data_below_param_value) AS num_labeled_above_threshold,
    min(num_labeled_examples) as num_labeled_examples, 
    min(evaluation_start_time) as evaluation_start_time,
    min(evaluation_end_time) as evaluation_end_time,
	--
    -- Promedio de precisión estocástica
    AVG(sp.precision) AS precision_stoc_val,
	--
    -- Promedio de recall estocástico (ya viene precalculado)
    AVG(sp.recall) AS recall_stoc_val
	--
FROM worst_shuffles sp
GROUP BY
    sp.model_id,
    sp.as_of_date,
    sp.parameter_value;
'''



query_add_evaluations = '''
with combined_results as (
    SELECT 
        rs.model_id,
        rs.as_of_date,
        rs.precision_stoc_val,
        rs.std_prec,
        rs.recall_stoc_val,
        rs.std_recall,
        bs.evaluation_start_time,
        bs.evaluation_end_time,
        bs.parameter_value,
        bs.total_cohorte,
        bs.num_labeled_above_threshold,
        bs.num_labeled_examples,
        bs.total_positive_labels,
        bs.precision_stoc_val as prec_best_value,
        bs.recall_stoc_val as recall_best_value,
        ws.precision_stoc_val as prec_worst_value,
        ws.recall_stoc_val as recall_worst_value
    FROM  results_from_random_shuffles as rs
    left join results_of_best_shuffles as bs
        on rs.model_id = bs.model_id 
        and rs.as_of_date = bs.as_of_date
        and rs.parameter_value = bs.parameter_value
    left join results_of_worst_shuffles as ws
        on rs.model_id = ws.model_id 
        and rs.as_of_date = ws.as_of_date
        and rs.parameter_value = ws.parameter_value
)
INSERT INTO custom_evaluation.new_evaluation (
    model_id, evaluation_start_time, evaluation_end_time, parameter, stochastic_value,
    num_labeled_examples, num_labeled_above_threshold, num_positive_labels,
    metric, worst_value, best_value, num_sort_trials, standard_deviation, experiment_hash, subset_hash
)
select 
    model_id,
    evaluation_start_time,
    evaluation_end_time,
    {parameter_expression} as parameter,
    precision_stoc_val as stochastic_value,
    num_labeled_examples,
    num_labeled_above_threshold,
    total_positive_labels as num_positive_labels,
    'precision@' as metric,
    prec_worst_value AS worst_value,
    prec_best_value AS best_value,
    10 as num_sort_trials,
    std_prec as standard_deviation,
    :exp_hash as experiment_hash,
    :units as subset_hash
from combined_results
--
union all
--
select 
    model_id,
    evaluation_start_time,
    evaluation_end_time,
    {parameter_expression} as parameter,
    recall_stoc_val as stochastic_value,
    num_labeled_examples,
    num_labeled_above_threshold,
    total_positive_labels as num_positive_labels,
    'recall@' as metric,
    recall_worst_value AS worst_value,
    recall_best_value AS best_value,
    10 as num_sort_trials,
    std_recall as standard_deviation,
    :exp_hash as experiment_hash,
    :units as subset_hash
from combined_results;
'''





