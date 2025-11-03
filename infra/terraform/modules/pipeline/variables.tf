variable "node_type_id" {
  description = "The node type ID for the cluster"
  type        = string
  default     = "Standard_DS3_v2"
}

variable "is_single_node" {
  description = "Whether to use a single node cluster (for trial tier)"
  type        = bool
  default     = true
}

variable "min_workers" {
  description = "Minimum number of workers when autoscaling"
  type        = number
  default     = 1
}

variable "max_workers" {
  description = "Maximum number of workers when autoscaling"
  type        = number
  default     = 2
}

variable "databricks_user_email" {
  description = "The email of the user to be assigned to the cluster for single user access."
  type        = string
}

variable "catalog_name" {
  description = "The name of the catalog to use for the POS data."
  type        = string
}