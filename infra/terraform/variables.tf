variable "resource_group_name" {
  description = "Name of the resource group"
  type        = string
  default     = "pos-pipeline-rg"
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "West Europe"
}

variable "storage_account_name" {
  description = "Name of the storage account"
  type        = string
  default     = "gallposdatastorage"
}

variable "node_type_id" {
  description = "Databricks node type for cluster"
  type        = string
  default     = "Standard_DS3_v2"
}

variable "user_email" {
  description = "Email of the user to be assigned to the cluster for single user access"
  type        = string
  default     = "joel.oduyemi@data2bots.com"
}