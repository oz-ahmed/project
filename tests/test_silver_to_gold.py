import pytest
from unittest.mock import patch
from src.silver_to_gold import silver_to_gold
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, LongType, TimestampType, DoubleType
from datetime import datetime

@pytest.fixture
def gold_test_config(tmp_path):
    """Creates a temporary config file for the gold transformation test."""
    config_data = {
        "silver": {
            "data": str(tmp_path / "delta/silver/data")
        },
        "gold": {
            "data": str(tmp_path / "delta/gold/data")
        }
    }
    return config_data

def test_silver_to_gold(spark: SparkSession, gold_test_config, tmp_path):
    """
    Tests the silver_to_gold transformation.
    """
    # Create dummy silver data
    silver_path = gold_test_config["silver"]["data"]
    silver_schema = StructType([
        StructField("start_timestamp", TimestampType()),
        StructField("store_id", LongType()),
        StructField("department_id", LongType()),
        StructField("item_id", LongType()),
        StructField("pos_item_id", StringType()),
        StructField("item_description", StringType()),
        StructField("amount", LongType()),
        StructField("quantity", LongType()),
        StructField("transaction_id", StringType()),
        StructField("discount_amount", LongType()),
        StructField("discount_id", LongType())
    ])
    silver_data = [
        (datetime(2025, 1, 1, 12), 1, 10, 101, "P101", "Item 1", 100, 1, "T1", 10, 1001),
        (datetime(2025, 1, 1, 13), 1, 10, 101, "P101", "Item 1", 150, 1, "T2", None, None)
    ]
    silver_df = spark.createDataFrame(silver_data, silver_schema)
    silver_df.write.format("delta").mode("overwrite").save(silver_path)

    # Mock Spark SQL
    with patch.object(spark, 'sql') as mock_sql:
        # Run the transformation
        silver_to_gold(spark, gold_test_config)

        # Verify the output gold table
        output_path = gold_test_config["gold"]["data"]
        gold_df = spark.read.format("delta").load(output_path)
        
        assert gold_df.count() == 1
        row = gold_df.first()
        assert row["total_sales_amount"] == 250
        assert row["total_quantity_sold"] == 2
        assert row["total_discount_amount"] == 10
        assert row["net_sales_amount"] == 240
        
        # Verify table creation
        mock_sql.assert_called_once_with(
            f"""
            CREATE OR REPLACE TABLE pos_catalog.pos_data.gold_data
            USING DELTA
            AS SELECT * FROM delta.`{output_path}`
        """
        )
