output "databricks_workspace_url" {
  description = "URL of the Databricks workspace"
  value       = data.azurerm_databricks_workspace.existing.workspace_url
}

output "pipeline_job_id" {
  description = "ID of the pipeline job"
  value       = module.pipeline.job_id
}

output "cluster_id" {
  description = "ID of the pipeline cluster"
  value       = module.pipeline.cluster_id
}

output "storage_account_name" {
  description = "Name of the storage account"
  value       = module.storage.storage_account_name
}
