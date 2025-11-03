from pyspark.sql import SparkSession
from pyspark.sql.functions import sum, avg, count, date_trunc, lit, coalesce, when, col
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

def silver_to_gold(spark: SparkSession, config: dict):
    """
    Transform silver layer data to a single comprehensive gold layer table in Unity Catalog.
    Creates business intelligence aggregations combining sales and discount analytics.
    
    Args:
        spark: SparkSession object
        config: Configuration dictionary from config.yaml
    """
    try:
        # Read silver data
        silver_path = config["silver"]["data"]
        
        logger.info(f"Reading silver data from {silver_path}")
        silver_df = spark.read.format("delta").load(silver_path)
        
        # Create comprehensive daily sales and item summary
        gold_df = silver_df.filter(col("item_id").isNotNull()).groupBy(
            date_trunc("day", "start_timestamp").alias("date"),
            "store_id",
            "department_id",
            "item_id",
            "pos_item_id",
            "item_description"
        ).agg(
            # Sales metrics
            sum("amount").alias("total_sales_amount"),
            sum("quantity").alias("total_quantity_sold"),
            count("transaction_id").alias("transaction_count"),
            avg("amount").alias("avg_item_amount"),
            
            # Discount metrics (properly linked from silver layer)
            sum(coalesce("discount_amount", lit(0))).alias("total_discount_amount"),
            avg(when(col("discount_amount").isNotNull(), col("discount_amount"))).alias("avg_discount_amount"),
            count(when(col("discount_id").isNotNull(), lit(1))).alias("discounted_items_count"),
            
            # Calculate discount penetration rate for this item/day
            (count(when(col("discount_id").isNotNull(), lit(1))) * 100.0 / count("transaction_id")).alias("discount_penetration_rate")
        ).withColumn(
            # Add calculated business metrics
            "net_sales_amount", 
            col("total_sales_amount") - col("total_discount_amount")
        ).withColumn(
            "discount_rate_percentage",
            when(col("total_sales_amount") > 0, 
                 (col("total_discount_amount") * 100.0 / col("total_sales_amount"))
            ).otherwise(0)
        ).withColumn(
            "avg_discount_per_transaction",
            when(col("discounted_items_count") > 0, 
                 col("total_discount_amount") / col("discounted_items_count")
            ).otherwise(0)
        ).withColumn("layer", lit("gold"))
        
        # Write to gold layer and register in Unity Catalog
        output_path = config["gold"]["data"]
        logger.info(f"Writing to gold layer at {output_path}")
        gold_df.write \
            .format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .partitionBy("date") \
            .save(output_path)
        
        # Create or replace table using AS SELECT to infer schema (only for Databricks)
        if config.get("environment") == "databricks":
            spark.sql(f"""
                CREATE OR REPLACE TABLE pos_catalog.pos_data.gold_data
                USING DELTA
                AS SELECT * FROM delta.`{output_path}`
            """)
            
            logger.info(f"Created/replaced gold table gold_data in Unity Catalog")
        else:
            logger.info(f"Skipping Unity Catalog table creation for local environment")
        
    except Exception as e:
        logger.error(f"Failed to transform silver to gold: {e}")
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
    parser = argparse.ArgumentParser(description='Transform silver to gold layer')
    parser.add_argument('--config-path', required=True, help='Path to config.yaml file')
    parser.add_argument('--input-path', help='Override input data path')
    parser.add_argument('--output-path', help='Override output data path')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config(args.config_path)
        
        # Override paths if provided
        if args.input_path:
            config["silver"]["data"] = args.input_path
        if args.output_path:
            config["gold"]["data"] = args.output_path
        
        # Initialize Spark session with Delta Lake configuration
        spark = SparkSession.builder \
            .appName("POS_Silver_to_Gold") \
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
            .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog") \
            .getOrCreate()
        
        # Run transformation
        logger.info("Starting silver to gold transformation")
        silver_to_gold(spark, config)
        logger.info("Silver to gold transformation completed successfully")
        
    except Exception as e:
        logger.error(f"Silver to gold job failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()