import pytest
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

@pytest.fixture(scope="session")
def spark():
    """
    Pytest fixture to create a Spark session for testing, with Delta Lake support.
    """
    builder = SparkSession.builder \
        .appName("Pytest-POS-Pipeline") \
        .master("local[*]") \
        .config("spark.sql.shuffle.partitions", "1") \
        .config("spark.driver.memory", "1g")

    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    
    yield spark
    
    spark.stop()
