resource "databricks_cluster" "pipeline_cluster" {
  cluster_name            = "pos-pipeline-cluster"
  spark_version           = "13.3.x-scala2.12"
  node_type_id            = var.node_type_id
  autotermination_minutes = 20
  data_security_mode      = "SINGLE_USER"
  single_user_name        = var.databricks_user_email

  spark_conf = {
    "spark.databricks.delta.preview.enabled" : "true",
    "spark.sql.catalog.spark_catalog" : "org.apache.spark.sql.delta.catalog.DeltaCatalog"
  }
  spark_env_vars = {
    "PYTHONPATH" = "/dbfs/FileStore/src"
  }
  num_workers = var.is_single_node ? 0 : null

  # Add autoscale configuration when not using single node mode
  dynamic "autoscale" {
    for_each = var.is_single_node ? [] : [1]
    content {
      min_workers = var.min_workers
      max_workers = var.max_workers
    }
  }

  library {
    pypi {
      package = "PyYAML"
    }
  }
}

resource "databricks_dbfs_file" "ingestion_script" {
  source = "${path.module}/../../../../src/ingestion.py"
  path   = "/FileStore/src/ingestion.py"
}

resource "databricks_dbfs_file" "bronze_to_silver_script" {
  source = "${path.module}/../../../../src/bronze_to_silver.py"
  path   = "/FileStore/src/bronze_to_silver.py"
}

resource "databricks_dbfs_file" "silver_to_gold_script" {
  source = "${path.module}/../../../../src/silver_to_gold.py"
  path   = "/FileStore/src/silver_to_gold.py"
}

resource "databricks_dbfs_file" "config_file" {
  source = "${path.module}/../../../../config/config.yaml"
  path   = "/FileStore/config/config.yaml"
}

resource "databricks_dbfs_file" "assignment_data" {
  source = "${path.module}/../../../../data/assignment_data.json"
  path   = "/FileStore/data/assignment_data.json"
}

resource "databricks_job" "pipeline_job" {
  name = "pos-data-pipeline-job"

  # Task 1: Ingest raw data to bronze layer
  task {
    task_key            = "ingest_to_bronze"
    existing_cluster_id = databricks_cluster.pipeline_cluster.cluster_id

    spark_python_task {
      python_file = "dbfs:/FileStore/src/ingestion.py"
      parameters  = ["--config-path", "/dbfs/FileStore/config/config.yaml"]
    }
  }

  # Task 2: Transform bronze to silver layer
  task {
    task_key            = "bronze_to_silver"
    existing_cluster_id = databricks_cluster.pipeline_cluster.cluster_id

    depends_on {
      task_key = "ingest_to_bronze"
    }

    spark_python_task {
      python_file = "dbfs:/FileStore/src/bronze_to_silver.py"
      parameters  = ["--config-path", "/dbfs/FileStore/config/config.yaml"]
    }
  }

  # Task 3: Transform silver to gold layer
  task {
    task_key            = "silver_to_gold"
    existing_cluster_id = databricks_cluster.pipeline_cluster.cluster_id

    depends_on {
      task_key = "bronze_to_silver"
    }

    spark_python_task {
      python_file = "dbfs:/FileStore/src/silver_to_gold.py"
      parameters  = ["--config-path", "/dbfs/FileStore/config/config.yaml"]
    }
  }

  email_notifications {
    on_failure = ["joetech.ooj@gmail.com"]
  }

  schedule {
    quartz_cron_expression = "0 0 0 * * ?" # Daily at midnight UTC
    timezone_id            = "UTC"
    pause_status           = "UNPAUSED"
  }
}

resource "databricks_schema" "pos_schema" {
  catalog_name  = var.catalog_name
  name          = "pos_data"
  comment       = "Schema for Point of Sale data"
  force_destroy = true
  depends_on    = [databricks_job.pipeline_job]
}