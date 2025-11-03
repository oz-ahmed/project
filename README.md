# POS Data Pipeline - Databricks & Azure

A production-ready data pipeline that implements the medallion architecture (Bronze → Silver → Gold) using Databricks, Delta Lake, and Azure infrastructure, all managed through Terraform.

## 🏗️ Architecture Overview

![Architecture Image](architecture.png)

This project implements a modern data lakehouse architecture:

- **Bronze Layer**: Raw transaction data ingested from JSON files
- **Silver Layer**: Cleaned and normalized transaction data with proper schema
- **Gold Layer**: Aggregated analytics-ready data for business intelligence
- **Infrastructure**: Fully automated Azure + Databricks deployment via Terraform
- **CI/CD**: Automated testing and deployment through GitHub Actions

## 📁 Project Structure

```
├── .github/workflows/          # CI/CD pipelines
│   ├── ci.yml                 # Python testing workflow
│   └── terraform.yml          # Infrastructure deployment
├── config/
│   └── config.yaml            # Pipeline configuration
├── data/
│   └── assignment_data.json   # Sample transaction data
├── infra/terraform/           # Infrastructure as Code
│   ├── main.tf               # Main Terraform configuration
│   ├── variables.tf          # Input variables
│   ├── outputs.tf            # Output values
│   └── modules/              # Reusable Terraform modules
│       ├── databricks/       # Databricks workspace setup
│       ├── pipeline/         # Data pipeline resources
│       └── storage/          # Azure storage configuration
├── src/                      # Data pipeline source code
│   ├── ingestion.py         # Bronze layer: Raw data ingestion
│   ├── bronze_to_silver.py  # Silver layer: Data transformation
│   ├── silver_to_gold.py    # Gold layer: Analytics aggregation
│   └── main.py              # Pipeline orchestration (Not in Use)
├── tests/                   # Unit tests
│   ├── conftest.py         # Shared test configuration
│   ├── test_ingestion.py   # Ingestion tests
│   ├── test_bronze_to_silver.py
│   └── test_silver_to_gold.py
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Development dependencies
└── pytest.ini             # Test configuration
```

## 🚀 Environment Setup

### Quick Local Development (Docker)

For local development and testing, you can run the entire pipeline using Docker with just two commands:

```bash
# Build the Docker image
docker compose build

# Run the pipeline
docker compose up
```

This will:
- Set up a complete PySpark environment with Delta Lake support
- Execute the full data pipeline (Bronze → Silver → Gold)
- Use local file paths instead of Azure storage
- Mount the source code for easy development

### Prerequisites

Before starting, ensure you have:

- **Azure CLI** installed and authenticated
- **Terraform** >= 1.0
- **Python** >= 3.8
- **Git** for version control

### 1. Azure Authentication

```bash
# Login to Azure
az login

# Set your subscription (replace with your subscription ID)
az account set --subscription "your-subscription-id"

# Create a service principal for Terraform
az ad sp create-for-rbac --role="Contributor" --scopes="/subscriptions/your-subscription-id"
```

Save the output values for the next step.

### 2. Configure Environment Variables

Create a `.env` file in the project root (this file is gitignored):

```bash
# Azure Authentication
export ARM_CLIENT_ID="your-client-id"
export ARM_CLIENT_SECRET="your-client-secret"
export ARM_SUBSCRIPTION_ID="your-subscription-id"
export ARM_TENANT_ID="your-tenant-id"
```

Load the environment:
```bash
source .env
```

## Databricks Configuration

### Configuration

Edit `config/config.yaml` to customize paths and settings:

```yaml
# Configuration for POS Data Pipeline
environment: "databricks"

data_path:
  local: "../data/assignment_data.json"
  databricks: "abfss://pos-data@gallposdatastorage.dfs.core.windows.net/assignment_data.json"

bronze:
  transactions: "abfss://pos-data@gallposdatastorage.dfs.core.windows.net/delta/bronze/transactions"

silver:
  data: "abfss://pos-data@gallposdatastorage.dfs.core.windows.net/delta/silver/data"

gold:
  data: "abfss://pos-data@gallposdatastorage.dfs.core.windows.net/delta/gold/data"

# Databricks specific configurations
databricks:
  cluster_id: "{{ cluster_id }}"
  workspace_url: "{{ workspace_url }}"

# Logging configuration
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### 3. Infrastructure Deployment

Navigate to the Terraform directory and deploy:

```bash
cd infra/terraform

# Initialize Terraform
terraform init

# Review the deployment plan
terraform plan

# Deploy the infrastructure
terraform apply
```

This will create:
- Azure Data Lake Storage Gen2
- Databricks workspace
- Unity Catalog metastore
- Required IAM roles and permissions

## 🧪 Testing

The project includes comprehensive unit tests:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_bronze_to_silver.py -v
```

### Test Structure

- **Unit Tests**: Test individual transformation functions in isolation
- **Integration Tests**: Test end-to-end pipeline execution
- **CI/CD**: Automated testing on every commit via GitHub Actions

## 📊 Data Flow

### 1. Ingestion (Bronze Layer)
- **Input**: Raw JSON transaction files
- **Process**: Minimal transformation, schema inference
- **Output**: Delta table with nested JSON structure
- **Location**: `bronze/transactions`

### 2. Transformation (Silver Layer)
- **Input**: Bronze Delta table
- **Process**: 
  - Flatten nested JSON structures
  - Data type conversion (timestamps, decimals)
  - Data quality validation
  - Deduplication
- **Output**: Normalized Delta table
- **Location**: `silver/data`

### 3. Aggregation (Gold Layer)
- **Input**: Silver Delta table
- **Process**:
  - Business metrics calculation
  - Aggregations by store, time, product
  - KPI derivation
- **Output**: Analytics-ready Delta table
- **Location**: `gold/analytics`

## 🔧 Key Technologies

- **Apache Spark**: Distributed data processing
- **Delta Lake**: ACID transactions and time travel
- **Databricks**: Managed Spark platform
- **Azure Data Lake Storage**: Scalable data storage
- **Unity Catalog**: Data governance and metadata management
- **Terraform**: Infrastructure as Code
- **GitHub Actions**: CI/CD automation
- **pytest**: Python testing framework

## 📈 Next Steps

Potential enhancements:
- Add data quality monitoring with Great Expectations
- Implement streaming ingestion with Kafka/Event Hubs
- Add ML model training and serving capabilities
- Implement data lineage tracking
- Add monitoring and alerting with Azure Monitor
