output "job_id" {
  description = "ID of the pipeline job"
  value       = databricks_job.pipeline_job.id
}

output "cluster_id" {
  description = "ID of the pipeline cluster"
  value       = databricks_cluster.pipeline_cluster.id
}
