output "storage_account_name" {
  value = azurerm_storage_account.storage.name
}

output "access_connector_id" {
  value = azurerm_databricks_access_connector.access_connector.id
}

output "access_connector_principal_id" {
  value = azurerm_databricks_access_connector.access_connector.identity[0].principal_id
}