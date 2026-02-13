# Databricks notebook source
# MAGIC %run ../env

# COMMAND ----------

# DBTITLE 1,Register function in Unity Catalog
# MAGIC %sql
# MAGIC CREATE OR REPLACE FUNCTION get_call_center_scores_by_rep(rep_id STRING)
# MAGIC RETURNS TABLE
# MAGIC RETURN
# MAGIC   SELECT 
# MAGIC         call_outcome,
# MAGIC         call_purpose,
# MAGIC         scorecard_json,
# MAGIC         total_score,
# MAGIC         transcript_summary
# MAGIC   FROM cmegdemos_catalog.telco_call_center_analytics.call_center_scores
# MAGIC   WHERE rep_id = rep_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM get_call_center_scores_by_rep('REP00000002')

# COMMAND ----------

# DBTITLE 1,Create rep lookup table
# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE call_center_rep_lookup AS
# MAGIC SELECT DISTINCT
# MAGIC   rep_id,
# MAGIC   rep_name
# MAGIC FROM cmegdemos_catalog.telco_call_center_analytics.call_center_scores
# MAGIC WHERE transcript IS NOT NULL
# MAGIC ORDER BY rep_id

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM call_center_rep_lookup;

# COMMAND ----------

# DBTITLE 1,Create function to get rep_id by name
# MAGIC %sql
# MAGIC CREATE OR REPLACE FUNCTION get_rep_id_by_name(rep_name STRING)
# MAGIC RETURNS STRING
# MAGIC RETURN
# MAGIC   SELECT rep_id
# MAGIC   FROM cmegdemos_catalog.telco_call_center_analytics.call_center_rep_lookup
# MAGIC   WHERE LOWER(rep_name) = LOWER(rep_name)
# MAGIC   LIMIT 1;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT get_rep_id_by_name('Emily Chen')
