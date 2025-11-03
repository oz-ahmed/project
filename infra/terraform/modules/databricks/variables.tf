variable "resource_group_name" {
  description = "Name of the resource group"
  type        = string
  default     = "gall_and_gall-case-rg"
}

variable "location" {
  description = "Azure region"
  type        = string
}

variable "databricks_workspace_name" {
  description = "Name of the Databricks workspace"
  type        = string
  default     = "gall_and_gall-case"
}

variable "access_connector_id" {
  description = "ID of the Databricks access connector"
  type        = string
}

variable "storage_account_name" {
  description = "Name of the storage account"
  type        = string
}