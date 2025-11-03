output "external_location_url" {
  description = "URL of the external location"
  value       = databricks_external_location.pos_data_location.url
}

output "catalog_name" {
  description = "Name of the Databricks catalog"
  value       = databricks_catalog.pos_catalog.name
}
