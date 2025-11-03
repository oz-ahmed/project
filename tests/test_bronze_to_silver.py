import pytest
from unittest.mock import patch, MagicMock
from src.bronze_to_silver import bronze_to_silver
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, LongType, ArrayType, DoubleType

def test_bronze_to_silver_basic(spark: SparkSession):
    """
    Basic unit test for bronze_to_silver function using mocks.
    Tests the function without requiring actual file I/O.
    """
    # Create test configuration
    test_config = {
        "bronze": {"transactions": "/test/bronze/path"},
        "silver": {"data": "/test/silver/path"}
    }
    
    # Define sample bronze data schema
    bronze_schema = StructType([
        StructField("after", StructType([
            StructField("TransactionID", StringType()),
            StructField("StoreID", StringType()),
            StructField("WorkstationID", StringType()),
            StructField("StartDateTimestamp", StringType()),
            StructField("EndDateTimestamp", StringType()),
            StructField("TenderDateTimestamp", StringType()),
            StructField("TransactionNumber", LongType()),
            StructField("OperatorID", StringType()),
            StructField("LineItem", ArrayType(StructType([
                StructField("SequenceNumber", LongType()),
                StructField("SalesItem", StructType([
                    StructField("ItemID", LongType()),
                    StructField("POSItemID", StringType()),
                    StructField("ItemDescription", StringType()),
                    StructField("Quantity", DoubleType()),
                    StructField("Amount", DoubleType()),
                    StructField("DepartmentID", StringType()),
                    StructField("AssortmentID", StringType())
                ])),
                StructField("Discount", StructType([
                    StructField("DiscountID", StringType()),
                    StructField("DiscountAmount", DoubleType()),
                    StructField("DiscountDescription", StringType()),
                    StructField("DiscountType", StringType())
                ]))
            ])))
        ]))
    ])
    
    # Create sample bronze data
    bronze_data = [
        ({"TransactionID": "T1", "StoreID": "S1", "WorkstationID": "W1", 
          "StartDateTimestamp": "20250101120000", "EndDateTimestamp": "20250101120100",
          "TenderDateTimestamp": "20250101120100", "TransactionNumber": 1001, "OperatorID": "OP1",
          "LineItem": [
              {"SequenceNumber": 1, 
               "SalesItem": {"ItemID": 101, "POSItemID": "P101", "ItemDescription": "Item A", 
                           "Quantity": 1.0, "Amount": 10.0, "DepartmentID": "D1", "AssortmentID": "A1"},
               "Discount": {"DiscountID": "DSC1", "DiscountAmount": 1.0, 
                          "DiscountDescription": "Promo", "DiscountType": "PERCENT"}}
          ]},)
    ]
    
    # Create mock bronze DataFrame
    bronze_df = spark.createDataFrame(bronze_data, bronze_schema)
    
    # Mock the spark.read.format().load() to return our test data
    mock_reader = MagicMock()
    mock_reader.format.return_value.load.return_value = bronze_df
    
    # Mock the DataFrameWriter chain
    mock_writer = MagicMock()
    mock_writer.format.return_value = mock_writer
    mock_writer.mode.return_value = mock_writer
    mock_writer.option.return_value = mock_writer
    mock_writer.partitionBy.return_value = mock_writer
    
    with patch.object(spark, 'read', mock_reader), \
         patch.object(spark, 'sql') as mock_sql:
        
        # Mock the DataFrame.write property
        with patch('pyspark.sql.DataFrame.write', mock_writer):
            # Run the function
            bronze_to_silver(spark, test_config)
        
        # Verify that read was called with correct path
        mock_reader.format.assert_called_with("delta")
        mock_reader.format.return_value.load.assert_called_with("/test/bronze/path")
        
        # Verify that write operations were called
        mock_writer.format.assert_called_with("delta")
        mock_writer.mode.assert_called_with("overwrite")
        mock_writer.option.assert_called_with("overwriteSchema", "true")
        
        # Verify that SQL was called to create the table
        mock_sql.assert_called_once()
        sql_call_args = mock_sql.call_args[0][0]
        assert "CREATE OR REPLACE TABLE pos_catalog.pos_data.silver_data" in sql_call_args
        assert "/test/silver/path" in sql_call_args
