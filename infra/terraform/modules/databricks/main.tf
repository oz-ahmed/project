resource "databricks_storage_credential" "access_credential" {
  name = "pos-storage-credential"
  azure_managed_identity {
    access_connector_id = var.access_connector_id
  }
}

resource "databricks_external_location" "pos_data_location" {
  name            = "pos-data-location"
  url             = "abfss://pos-data@${var.storage_account_name}.dfs.core.windows.net/"
  credential_name = databricks_storage_credential.access_credential.name
  depends_on      = [databricks_storage_credential.access_credential]
  force_destroy   = true
}

resource "databricks_catalog" "pos_catalog" {
  name          = "pos_catalog"
  comment       = "Catalog for Point of Sale data"
  storage_root  = "abfss://pos-data@${var.storage_account_name}.dfs.core.windows.net/pos_catalog"
  force_destroy = true
  depends_on    = [databricks_external_location.pos_data_location]
}