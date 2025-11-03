from pyspark.sql import SparkSession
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

def ingest_raw_to_bronze(spark: SparkSession, config: dict):
    """
    Ingest raw JSON data into the bronze layer as a Delta table in the Hive metastore, using an external location.
    
    Args:
        spark: SparkSession object
        config: Configuration dictionary from config.yaml
    """
    try:
        # Determine input and output paths
        input_path = config["data_path"][config["environment"]]
        output_path = config["bronze"]["transactions"]
        table_name = "pos_catalog.pos_data.bronze_transactions"
        
        # Read JSON data
        logger.info(f"Reading JSON data from {input_path}")
        raw_df = spark.read.option("multiLine", "true").json(input_path)
        
        # Write to bronze layer as Delta table
        logger.info(f"Writing to bronze layer at {output_path}")
        raw_df.write \
            .format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .save(output_path)
        
        # Create external table in Unity Catalog (only for Databricks environment)
        if config.get("environment") == "databricks":
            spark.sql(f"CREATE SCHEMA IF NOT EXISTS pos_catalog.pos_data")
            
            # Create or replace table using AS SELECT to infer schema
            spark.sql(f"""
                CREATE OR REPLACE TABLE {table_name}
                USING DELTA
                AS SELECT * FROM delta.`{output_path}`
            """)
            
            logger.info(f"Created/replaced bronze table {table_name} in Unity Catalog")
        else:
            logger.info(f"Skipping Unity Catalog table creation for local environment")
        
    except Exception as e:
        logger.error(f"Failed to ingest data to bronze layer: {e}")
        raise

def load_config(config_path: str) -> dict:
    """Loads configuration from a YAML file."""
    try:
        with open(config_path, "r") as config_file:
            return yaml.safe_load(config_file)
    except FileNotFoundError:
        logger.error(f"Configuration file not found at {config_path}")
        raise
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        raise

def main():
    """Main function for independent script execution."""
    parser = argparse.ArgumentParser(description="Ingest raw data to the bronze layer.")
    parser.add_argument("--config-path", required=True, help="Path to the config.yaml file.")
    args = parser.parse_args()

    try:
        # Load configuration
        config = load_config(args.config_path)

        # Initialize Spark session with Delta Lake configuration
        spark = SparkSession.builder \
            .appName("POS_Ingest_to_Bronze") \
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
            .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog") \
            .getOrCreate()

        # Run ingestion
        ingest_raw_to_bronze(spark, config)

    except Exception as e:
        logger.error(f"Ingestion job failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()