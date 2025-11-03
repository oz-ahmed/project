from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp, explode, lit, when, concat, lpad
import logging
import yaml
import argparse
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def bronze_to_silver(spark: SparkSession, config: dict):
    """
    Transform bronze layer data to a single silver layer table in the Hive metastore, using an external location.
    
    Args:
        spark: SparkSession object
        config: Configuration dictionary from config.yaml
    """
    try:
        # Read bronze data
        bronze_path = config["bronze"]["transactions"]
        
        logger.info(f"Reading bronze data from {bronze_path}")
        bronze_df = spark.read.format("delta").load(bronze_path)
        
        # Extract Transactions data - convert numeric timestamps to proper format first
        transactions_df = bronze_df.select(
            col("after.TransactionID").alias("transaction_id"),
            col("after.StoreID").alias("store_id"),
            col("after.WorkstationID").alias("workstation_id"),
            to_timestamp(col("after.StartDateTimestamp").cast("string"), "yyyyMMddHHmmss").alias("start_timestamp"),
            to_timestamp(col("after.EndDateTimestamp").cast("string"), "yyyyMMddHHmmss").alias("end_timestamp"),
            to_timestamp(col("after.TenderDateTimestamp").cast("string"), "yyyyMMddHHmmss").alias("tender_timestamp"),
            col("after.TransactionNumber").alias("transaction_number"),
            col("after.OperatorID").alias("operator_id")
        ).dropDuplicates(["transaction_id"])
        
        # Explode LineItem array and flatten all data in one step
        line_items_flat_df = bronze_df.select(
            col("after.TransactionID").alias("transaction_id"),
            explode("after.LineItem").alias("line_item")
        ).select(
            col("transaction_id"),
            col("line_item.SequenceNumber").alias("sequence_number"),
            # Sales item fields
            col("line_item.SalesItem.ItemID").alias("item_id"),
            col("line_item.SalesItem.POSItemID").alias("pos_item_id"),
            col("line_item.SalesItem.ItemDescription").alias("item_description"),
            col("line_item.SalesItem.Quantity").alias("quantity"),
            col("line_item.SalesItem.Amount").alias("amount"),
            col("line_item.SalesItem.DepartmentID").alias("department_id"),
            col("line_item.SalesItem.AssortmentID").alias("assortment_id"),
            # Discount fields
            col("line_item.Discount.DiscountID").alias("discount_id"),
            col("line_item.Discount.DiscountAmount").alias("discount_amount"),
            col("line_item.Discount.DiscountDescription").alias("discount_description"),
            col("line_item.Discount.DiscountType").alias("discount_type")
        ).dropDuplicates(["transaction_id", "sequence_number"])
        
        # Combine transactions with line items
        silver_df = transactions_df.join(
            line_items_flat_df,
            ["transaction_id"],
            "left_outer"
        ).withColumn("layer", lit("silver"))
        
        # Write to silver layer and register in Unity Catalog
        output_path = config["silver"]["data"]
        logger.info(f"Writing to silver layer at {output_path}")
        silver_df.write \
            .format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .partitionBy("start_timestamp") \
            .save(output_path)
        
        # Create or replace table using AS SELECT to infer schema (only for Databricks)
        if config.get("environment") == "databricks":
            spark.sql(f"""
                CREATE OR REPLACE TABLE pos_catalog.pos_data.silver_data
                USING DELTA
                AS SELECT * FROM delta.`{output_path}`
            """)
            
            logger.info(f"Created/replaced silver table silver_data in Unity Catalog")
        else:
            logger.info(f"Skipping Unity Catalog table creation for local environment")
        
    except Exception as e:
        logger.error(f"Failed to transform bronze to silver: {e}")
        raise


def load_config(config_path):
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as file:
            return yaml.safe_load(file)
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        raise


def main():
    """Main function for independent script execution"""
    parser = argparse.ArgumentParser(description='Transform bronze to silver layer')
    parser.add_argument('--config-path', required=True, help='Path to config.yaml file')
    parser.add_argument('--input-path', help='Override input data path')
    parser.add_argument('--output-path', help='Override output data path')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config(args.config_path)
        
        # Override paths if provided
        if args.input_path:
            config["bronze"]["transactions"] = args.input_path
        if args.output_path:
            config["silver"]["data"] = args.output_path
        
        # Initialize Spark session with Delta Lake configuration
        spark = SparkSession.builder \
            .appName("POS_Bronze_to_Silver") \
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
            .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog") \
            .getOrCreate()
        
        # Run transformation
        logger.info("Starting bronze to silver transformation")
        bronze_to_silver(spark, config)
        logger.info("Bronze to silver transformation completed successfully")
        
    except Exception as e:
        logger.error(f"Bronze to silver job failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()