import re
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, BooleanType, MapType
from pyspark.sql.functions import udf, col, size

# Spark session initialization
def initialize_spark():
    return SparkSession.builder.appName("WikipediaArtworkExtractor") \
    .config("spark.executor.memory", "6g") \
    .config("spark.driver.memory", "4g") \
    .config("spark.network.timeout", "600s") \
    .config("spark.executor.heartbeatInterval", "100s") \
    .getOrCreate()


# Load XML with schema filtering
def load_wikipedia_dump(spark, file_path):
    schema = StructType([
        StructField("title", StringType(), True),
        StructField("revision", StructType([
            StructField("text", StringType(), True)
        ]), True)
    ])
    wiki_df = spark.read \
        .format('com.databricks.spark.xml') \
        .options(rowTag="page" """, mode="PERMISSIVE""") \
        .schema(schema) \
        .load(file_path)
    return wiki_df.select("title", col("revision.text").alias("text"))

# Define regex patterns for extraction
infobox_pattern = re.compile(r"{{\s*[i,I]nfobox\s+([a,A]rtwork|[p,P]ainting)", re.DOTALL)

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


def extract_artwork_data(text):

    if text is None:
        return None

    artwork = False
    if re.search(infobox_pattern, text):
        artwork = True
        #print(text)


    extracted_data = {}
    
    if artwork:
        #extracted_data["infobox"] = extract_infobox(text)
        extracted_data["title"] = extract_title(text)
        extracted_data["artist"] = extract_artist(text)
        extracted_data["year"] = extract_year(text)
        #extracted_data["type_medium"] = extract_medium(text)
        #extracted_data["dimensionsM"] = extract_dimM(text)
        #extracted_data["dimensionsI"] = extract_dimI(text)
        #extracted_data["museum"] = extract_museum(text)
        #extracted_data["city"] = extract_city(text)
        #extracted_data["categories"] = extract_category(text)
        #extracted_data["first_text"] = extract_text(text)

        #print(extracted_data)
    

        return extracted_data
    return None


def _clean_wiki_syntax(text):
    """
    Clean Wikipedia-specific syntax, like removing [[ ]] links and handling pipe links.
    """
    # Handle links with pipe syntax (e.g., [[link|text]])
    text = re.sub(r"\[\[(.*?)\|(.*?)\]\]", r"\2", text)
    # Handle simple links (e.g., [[text]])
    text = re.sub(r"\[\[(.*?)\]\]", r"\1", text)
    # Normalize whitespace
    #text = re.sub(r"\s+", " ", text).strip()
    return text

def extract_infobox(text):
    
    title = re.search(infobox_pattern, text)
    return title.group(0).strip() if title else None

def extract_title(text):
    
    title = re.search(title_pattern, text)
    return title.group(1).strip() if title else None

def extract_artist(text):
    
    artist = re.search(artist_pattern, text)
    return artist.group(1).strip() if artist else None

def extract_year(text):
    
    year = re.search(year_pattern, text)
    return year.group(1).strip() if year else None

def extract_medium(text):
    
    type_match = re.search(type_pattern, text)
    medium_match = re.search(medium_pattern, text)
    if type_match and medium_match:
        return f"{type_match.group(1).strip()} {medium_match.group(1).strip()}"
    elif type_match:
        return type_match.group(1).strip()
    elif medium_match:
        return medium_match.group(1).strip()
    
    return None

def extract_dimM(text):
    
    height_metric_match = re.search(height_metric_pattern, text)
    width_metric_match = re.search(width_metric_pattern, text)
    if height_metric_match and width_metric_match:
        return f"{height_metric_match.group(1).strip()} x {width_metric_match.group(1).strip()}"
    return None

def extract_dimI(text):
    
    height_imperial_match = re.search(height_imperial_pattern, text)
    width_imperial_match = re.search(width_imperial_pattern, text)
    if height_imperial_match and width_imperial_match:
        return f"{height_imperial_match.group(1).strip()} x {width_imperial_match.group(1).strip()}"
    return None

def extract_city(text):
    
    city = re.search(city_pattern, text)
    return city.group(1).strip() if city else None

def extract_museum(text):
    
    museum = re.search(museum_pattern, text)
    return museum.group(1).strip() if museum else None

def extract_category(text):
    
    category_matches = re.search(category_pattern, text)
    defaultsort_match = re.search(defaultsort_pattern, text)
    if category_matches or defaultsort_match:
        joined = " ".join(category_matches + [defaultsort_match.group(1).strip()] if defaultsort_match else [])
    return joined if joined else None

def extract_text(text):

    # Step 1: Regex to capture everything after the Speciesbox ends and before the first '=='
    abstract_pattern = re.compile(
        r"}}\s*"  # Match the closing '}}' of the Speciesbox
        r"(.+?)"  # Capture all content after the Speciesbox
        r"(?=\n==)",  # Stop at the first '=='
        re.DOTALL
    )

    match = re.search(abstract_pattern, text)
    if match:
        # Step 2: Clean up unnecessary characters
        abstract = match.group(1).strip()

        # Remove any citation templates like {{Cite web}}, etc.
        abstract = re.sub(r'\{\{.*?\}\}', '', abstract)

        # Remove references like <ref>...</ref>
        abstract = re.sub(r'<ref.*?>.*?</ref>', '', abstract)

        # Remove inline links (e.g., [[link|text]])
        abstract = re.sub(r'\[\[.*?\|.*?\]\]', '', abstract)
        abstract = re.sub(r'\[\[.*?\]\]', '', abstract)

        # Remove extra whitespace and line breaks
        abstract = re.sub(r'\s+', ' ', abstract).strip()

        return abstract

    return None

if __name__ == "__main__":
    spark = initialize_spark()
    file_path = "C:/Users/lubom/Downloads/enwiki-latest-pages-articles.xml/enwiki-latest-pages-articles.xml" # wikipedia_test
    #file_path = "C:/Users/lubom/Downloads/enwiki-latest-pages-articles.xml/wikipedia_test.xml" # wikipedia_test
    wiki_df = load_wikipedia_dump(spark, file_path)
    
    extract_artwork_data_udf = udf(lambda text: extract_artwork_data(text), MapType(StringType(), StringType()))

    wiki_df = wiki_df.withColumn("artwork_data", extract_artwork_data_udf(col("text")))


    result_df = wiki_df.filter(col("artwork_data").isNotNull() & (size(col("artwork_data")) > 0))

    # Drop the 'text' column from the output
    result_df = result_df.drop("text")

    # Drop other columns, keeping only the formatted output_line
    # result_df = result_df.select("output_line")


    print(result_df)

    # Save the results to a JSON file
    output_path = "C:/Users/lubom/Desktop/stu/7sem/vinf/zadanie1/scripts/extracted"

    result_df.write.mode("overwrite").json(output_path)

    """
    try:
        # Attempt to write the DataFrame to JSON
        result_df.write.mode("overwrite").json(output_path)

    except Exception as e:
        # Print the error
        print("An error occurred:", str(e))
        
        # Print the DataFrame contents for debugging
        print("DataFrame contents:")
        
        result_df.show(truncate=False)

        # Optionally, write the DataFrame to a CSV for further inspection
        debug_output_path = "debug_output.csv"
        result_df.write.mode("overwrite").csv(debug_output_path)
        print(f"Debug output written to {debug_output_path}")
    """
    print(f"Extracted data saved to {output_path}")

    spark.stop()


# pip3 install pyspark --break-system-packages