import pytest
import yaml
from unittest.mock import patch, MagicMock
from src.ingestion import ingest_raw_to_bronze
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, LongType, ArrayType

@pytest.fixture
def test_config(tmp_path):
    """Creates a temporary config file for testing."""
    config_data = {
        "environment": "local",
        "data_path": {
            "local": str(tmp_path / "assignment_data.json")
        },
        "bronze": {
            "transactions": str(tmp_path / "delta/bronze/transactions")
        }
    }
    config_path = tmp_path / "config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(config_data, f)
    return config_data

def test_ingest_raw_to_bronze(spark: SparkSession, test_config, tmp_path):
    """
    Tests the ingest_raw_to_bronze function.
    """
    # Create dummy input data
    input_data_path = test_config["data_path"]["local"]
    dummy_data = """
    [
        {
            "TransactionID": "T123",
            "LineItem": [
                {"SalesItem": {"ItemID": 1}}
            ]
        }
    ]
    """
    with open(input_data_path, "w") as f:
        f.write(dummy_data)

    # Mock Spark SQL to avoid actual table creation
    with patch.object(spark, 'sql') as mock_sql:
        # Run the ingestion function
        ingest_raw_to_bronze(spark, test_config)

        # Verify the output Delta table
        output_path = test_config["bronze"]["transactions"]
        df = spark.read.format("delta").load(output_path)
        
        assert df.count() == 1
        assert df.select("TransactionID").first()[0] == "T123"
        
        # Verify that schema creation and table creation were called
        mock_sql.assert_any_call("CREATE SCHEMA IF NOT EXISTS pos_catalog.pos_data")
        mock_sql.assert_any_call(
            f"""
            CREATE OR REPLACE TABLE pos_catalog.pos_data.bronze_transactions
            USING DELTA
            AS SELECT * FROM delta.`{output_path}`
        """
        )
