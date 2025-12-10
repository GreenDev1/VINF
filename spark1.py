import re
from pyspark.sql import SparkSession
from pyspark.sql.functions import udf, col
from pyspark.sql.types import StringType
import os

# Initialize Spark session
def initialize_spark():
    return SparkSession.builder.appName("ProcessWikiDump") \
    .config("spark.network.timeout", "600s") \
    .config("spark.executor.heartbeatInterval", "100s") \
    .getOrCreate()

# Load XML data with schema
def load_wikipedia_dump(spark, file_path):
    # Define schema for the XML structure
    from pyspark.sql.types import StructType, StructField, StringType
    schema = StructType([
        StructField("title", StringType(), True),
        StructField("revision", StructType([
            StructField("text", StringType(), True)
        ]), True)
    ])
    wiki_df = spark.read \
        .format('com.databricks.spark.xml') \
        .options(rowTag="page") \
        .schema(schema) \
        .load(file_path)
    return wiki_df.select("title", col("revision.text").alias("text"))

infobox_pattern = re.compile(r"{{\s*[i,I]nfobox\s+([a,A]rtwork\|[p,P]ainting)", re.DOTALL)

# Regex patterns for individual fields
title_pattern = re.compile(r"^\s*\|\s*[T,t]itle\s*=_*(.+)", re.DOTALL)
artist_pattern = re.compile(r"^\s*\|\s*[A,a]rtist\s*=_*(.+?)", re.DOTALL)
year_pattern = re.compile(r"^\s*\|\s*[Y,y]ear\s*=_*(\d+)", re.DOTALL)
type_pattern = re.compile(r"^\s*\|\s*[T,t]ype\s*=_*(.+)", re.DOTALL)
medium_pattern = re.compile(r"^\s*\|\s*[M,m]edium\s*=_*(.+?)", re.DOTALL)
height_metric_pattern = re.compile(r"^\s*\|\s*[H,h]eight_metric\s*=_*(.+)", re.DOTALL)
width_metric_pattern = re.compile(r"^\s*\|\s*[W,w]idth_metric\s*=_*(.+)", re.DOTALL)
height_imperial_pattern = re.compile(r"^\s*\|\s*[H,h]eight_imperial\s*=_*(.+)", re.DOTALL)
width_imperial_pattern = re.compile(r"^\s*\|\s*[W,w]idth_imperial\s*=_*(.+)", re.DOTALL)
museum_pattern = re.compile(r"^\s*\|\s*[M,m]useum\s*=_*(.+?)", re.DOTALL)
city_pattern = re.compile(r"^\s*\|\s*[C,c]ity\s*=_*(.+?)", re.DOTALL)
text_pattern = re.compile(r"'''''[\s\S]*?(?=\n==)", re.MULTILINE)
category_pattern = re.compile(r"\[\[[C,c]ategory:(.*?)\]\]", re.DOTALL)
defaultsort_pattern = re.compile(r"\{\{DEFAULTSORT:(.*?)\}\}", re.DOTALL)


# Define UDF to extract artists using regex
def extract_artist(text):

    extracted_data = {}

    extracted_data["title"] 

    if text is None:
        return None
    match = re.search(r"^\s*\|\s*artist\s*=_*\[\[(.+?)\]\]", text, re.DOTALL)
    return artist_pattern.group(1).strip() if match else None


extract_artist_udf = udf(extract_artist, StringType())

# Process the Wikipedia dump
def process_wiki_dump(input_path, output_path):
    try:
        spark = initialize_spark()

        # Load the Wikipedia dump
        wiki_df = load_wikipedia_dump(spark, input_path)

        # Extract artists
        artists_df = wiki_df.withColumn("artist", extract_artist_udf(col("text")))

        # Filter out rows where no artist is found
        filtered_artists_df = artists_df.filter(col("artist").isNotNull())

        print("Number of rows:", filtered_artists_df.count())
        filtered_artists_df.show(truncate=False)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Write results periodically in append mode
        filtered_artists_df.write.mode("overwrite").text(output_path)
    
    except Exception as e:
        print("Error encountered:", str(e))
        raise

    finally:
        spark.stop()

# Main execution
if __name__ == "__main__":
    input_path = "C:/Users/lubom/Downloads/enwiki-latest-pages-articles.xml/enwiki-latest-pages-articles.xml"
    output_path = "C:/Users/lubom/Desktop/stu/7sem/vinf/zadanie1/scripts/extracted"
    process_wiki_dump(input_path, output_path)
