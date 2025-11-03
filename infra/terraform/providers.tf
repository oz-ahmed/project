terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "4.37.0"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "1.85.0"
    }
  }

  required_version = ">= 1.0"

  backend "azurerm" {
    resource_group_name  = "gall_and_gall-case-rg"
    storage_account_name = "galltfstate"
    container_name       = "tfstate-prod"
    key                  = "terraform.tfstate"
  }
}

provider "azurerm" {
  features {}
  subscription_id = "1df2b9c4-0349-4745-9e86-f224a474bf57"
}

provider "databricks" {
  host = data.azurerm_databricks_workspace.existing.workspace_url
}