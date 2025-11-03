import yaml
import logging
import argparse
from pyspark.sql import SparkSession
from ingestion import ingest_raw_to_bronze
from bronze_to_silver import bronze_to_silver
from silver_to_gold import silver_to_gold

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="POS Data Pipeline")
    parser.add_argument("--config-path", default="config/config.yaml", 
                       help="Path to configuration file")
    args = parser.parse_args()
    
    # Load configuration
    with open(args.config_path, "r") as config_file:
        config = yaml.safe_load(config_file)
    
    # Initialize Spark session with Delta Lake configuration
    spark = SparkSession.builder \
        .appName("POSDataPipeline") \
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog") \
        .config("spark.jars.packages", "io.delta:delta-spark_2.12:3.2.0") \
        .getOrCreate()
    
    try:
        # Step 1: Ingest raw data to bronze layer
        logger.info("Ingesting raw data to bronze layer")
        ingest_raw_to_bronze(spark, config)
        
        # Step 2: Transform bronze to silver
        logger.info("Transforming bronze to silver")
        bronze_to_silver(spark, config)
        
        # Step 3: Transform silver to gold
        logger.info("Transforming silver to gold")
        silver_to_gold(spark, config)
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        raise
    finally:
        # Stop Spark session
        spark.stop()
    
    logger.info("Data pipeline completed successfully")

if __name__ == "__main__":
    main()