data "azurerm_resource_group" "rg" {
  name = "gall_and_gall-case-rg"
}

data "azurerm_databricks_workspace" "existing" {
  name                = "gall_and_gall-case"
  resource_group_name = data.azurerm_resource_group.rg.name
}

module "storage" {
  source               = "./modules/storage"
  resource_group_name  = data.azurerm_resource_group.rg.name
  location             = var.location
  storage_account_name = var.storage_account_name
}

module "databricks" {
  source                    = "./modules/databricks"
  storage_account_name      = module.storage.storage_account_name
  access_connector_id       = module.storage.access_connector_id
  location                  = data.azurerm_resource_group.rg.location
  resource_group_name       = data.azurerm_resource_group.rg.name
  databricks_workspace_name = data.azurerm_databricks_workspace.existing.name

  depends_on = [module.storage]
}

module "pipeline" {
  source                = "./modules/pipeline"
  node_type_id          = var.node_type_id
  databricks_user_email = var.user_email
  is_single_node        = false
  catalog_name          = module.databricks.catalog_name
}