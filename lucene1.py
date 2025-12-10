import os, re, json
from difflib import SequenceMatcher

import lucene
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.document import Document, Field, TextField
from org.apache.lucene.index import IndexWriter, IndexWriterConfig, DirectoryReader, Term
from org.apache.lucene.queryparser.classic import QueryParser
from org.apache.lucene.search import WildcardQuery
from org.apache.lucene.search import IndexSearcher, BooleanQuery, BooleanClause, BoostQuery, Sort, SortField
from org.apache.lucene.store import MMapDirectory
from java.nio.file import Paths

def initialize_lucene():
    """Initializes the PyLucene JVM."""
    lucene.initVM()

def create_index(data, index_dir):
    """Creates a Lucene index for the provided plant data."""
    analyzer = StandardAnalyzer()
    config = IndexWriterConfig(analyzer)
    directory = MMapDirectory(Paths.get(index_dir))
    writer = IndexWriter(directory, config)

    # Clear the index before adding new data
    #writer.deleteAll()

    for plant in data:
        doc = Document()
        for field_name, field_value in plant.items():
            if isinstance(field_value, str):  # Ensure value is a string
                doc.add(TextField(field_name.lower(), field_value, Field.Store.YES))
        writer.addDocument(doc)  # Add document to the index
    
    writer.close()
    print(f"Index created at: {index_dir}")


def search_index(query_dict, index_dir, n_results=10):
    """
    Searches the Lucene index based on user-provided filters and prints detailed results.

    :param query_dict: A dictionary where keys are field names and values are search terms.
    :param index_dir: Path to the directory where the index is stored.
    :param n_results: The number of results to retrieve (default is 10).
    :param use_wildcard: If True, enables wildcard search for substring matching.
    """
    # Set up the directory and reader for the index
    directory = MMapDirectory(Paths.get(index_dir))
    reader = DirectoryReader.open(directory)
    searcher = IndexSearcher(reader)
    analyzer = StandardAnalyzer()

    # Build a BooleanQuery combining filters for each field
    boolean_query = BooleanQuery.Builder()

    for field, value in query_dict.items():
        if value:
            use_wildcard = False
            if "*" in value:
                use_wildcard = True
            if use_wildcard:
                # Use WildcardQuery if Term is available
                try:
                    wildcard_query = WildcardQuery(Term(field, f"{value.lower()}"))
                    query = BoostQuery(wildcard_query, 2.0 if field == "title" else 1.0)
                except NameError:  # Fallback for Term import issues
                    query = QueryParser(field, analyzer).parse(f"*{value}*")
            else:
                query = QueryParser(field, analyzer).parse(value)
                if field == "title":
                    query = BoostQuery(query, 2.0)
            boolean_query.add(query, BooleanClause.Occur.MUST)

    final_query = boolean_query.build()
    print(f"Executing query: {final_query}")

    # Execute the query and retrieve results sorted by score
    hits = searcher.search(final_query, n_results).scoreDocs

    print(f"Found {len(hits)} results:")

    for hit in hits:
        doc = searcher.doc(hit.doc)
        # Retrieve specific fields explicitly
        title = doc.get("title")
        genus = doc.get("genus")
        family = doc.get("Family")
        common_name = doc.get("Common Name")
        nwtchars = doc.get("Noteworthy Characteristics")

        print("Document ID:", hit.doc)
        print("Score:", hit.score)
        print("Title:", title or "N/A")
        print("Genus:", genus or "N/A")
        print("Family:", family or "N/A")
        print("Common Name:", common_name or "N/A")
        print("Noteworthy Characteristics:", nwtchars or "N/A")

        # Include all fields from the query_dict in the output
        for field in query_dict.keys():
            if field not in ["title", "genus", "family", "common_name"]:  # Avoid duplicates
                value = doc.get(field)
                print(f"{field.capitalize()}: {value or 'N/A'}")

        print("-" * 30)

    # Close the reader to free resources
    reader.close()

def read_first_project_data(limit=None):
    """Reads and processes data from the previous project."""
    ff = open(f"/home/adam/Plocha/skola/7. Semester/VINF/index.json", 'r')
    indexi = json.load(ff)

    count = 0
    for url, filename in indexi.items():
        print(filename)
        if limit != -1:
            if limit and count >= limit:
                break
        try:
            with open(f"/home/adam/Plocha/skola/7. Semester/VINF/{filename}", 'r') as f:
                match_doc_id = re.search(r"\d+", filename)
                if match_doc_id:
                    doc_id = match_doc_id.group()
                    data = extract_plant_info(f.read())
                    data["path"] = f"/home/adam/Plocha/skola/7. Semester/VINF/{filename}"
                    count += 1
                    yield data
                else:
                    print("No number found.")
        except Exception as e:
            print(f"Error processing {filename}: {e}")
            continue

def extract_plant_info(html_content):
    """Extract plant information from HTML content using regex patterns."""
    patterns = {
        'Title': r'<span id="dnn_srTitle_lblTitle">\s*(.*?)\s*</span>',
        'Common Name': r'<div class="row" id="MainContentPlaceHolder_CommonNameRow">\s*Common Name:\s*(.*?)\s*</div>',
        'Type': r'<div class="row" id="MainContentPlaceHolder_TypeRow">\s*Type:\s*(.*?)\s*</div>',
        'Family': r'<div class="row" id="MainContentPlaceHolder_FamilyRow">\s*Family:\s*(.*?)\s*</div>',
        'Zone': r'<div class="row" id="MainContentPlaceHolder_ZoneRow">\s*Zone:\s*(.*?)\s*</div>',
        'Height': r'<div class="row" id="MainContentPlaceHolder_HeightRow">\s*Height:\s*(.*?)\s*</div>',
        'Spread': r'<div class="row" id="MainContentPlaceHolder_SpreadRow">\s*Spread:\s*(.*?)\s*</div>',
        'Bloom Time': r'<div class="row" id="MainContentPlaceHolder_BloomTimeRow">\s*Bloom Time:\s*(.*?)\s*</div>',
        'Bloom Description': r'<div class="row" id="MainContentPlaceHolder_ColorTextRow">\s*Bloom Description:\s*(.*?)\s*</div>',
        'Sun': r'<div class="row" id="MainContentPlaceHolder_SunRow">\s*Sun:\s*(.*?)\s*</div>',
        'Water': r'<div class="row" id="MainContentPlaceHolder_WaterRow">\s*Water:\s*(.*?)\s*</div>',
        'Maintenance': r'<div class="row" id="MainContentPlaceHolder_MaintenanceRow">\s*Maintenance:\s*(.*?)\s*</div>',
        'Suggested Use': r'<div class="row">\s*Suggested Use:\s*(.*?)\s*</div>',
        'Flower': r'<div class="row">\s*Flower:\s*(.*?)\s*</div>',
        'Leaf': r'<div class="row">\s*Leaf:\s*(.*?)\s*</div>',
        'Tolerate': r'<div class="row">\s*Tolerate:\s*(.*?)\s*</div>',
        'Culture': r'<div class="row" id="MainContentPlaceHolder_CultureRow">.*?<p>(.*?)</p>',
        'Noteworthy Characteristics': r'<div class="row" id="MainContentPlaceHolder_NoteworthyRow">.*?<p>(.*?)</p>',
        'Problems': r'<div class="row" id="MainContentPlaceHolder_ProblemsRow">.*?<p>(.*?)</p>',
        'Uses': r'<div class="row" id="MainContentPlaceHolder_GardenUsesRow">.*?<p>(.*?)</p>',
    }

    plant_info = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, html_content, re.DOTALL)
        if match:
            plant_info[key] = re.sub(r'<.*?>', '', match.group(1)).strip()
    return plant_info

"""
def merge_json_files_recursive(root_folder):
    combined_data = []
    counter = 0

    # Walk through all directories and subdirectories
    for dirpath, _, filenames in os.walk(root_folder):
        for filename in filenames:
            if filename.endswith(".json"):  # Process only JSON files
                counter += 1
                file_path = os.path.join(dirpath, filename)
                with open(file_path, 'r', encoding='utf-8') as file:
                    # here read file, add [] to start and end and to the end of every line add ,
                    try:
                        # Load JSON data and append to the list
                        data = json.load(file)
                        combined_data.append(data)
                    except json.JSONDecodeError as e:
                        print(f"Error decoding JSON in file {file_path}: {e}")
                        

    print(f"Total JSON files processed: {counter}")

    return combined_data
"""

def merge_json_files_recursive(root_folder):
    """
    Recursively reads all JSON files in the specified folder and its subfolders, 
    and combines their contents into one array.
    
    If a JSON file fails to load, attempts to fix the content by:
    - Wrapping the content in [].
    - Adding commas at the end of each line except the last line.
    
    :param root_folder: Path to the root folder containing JSON files in subfolders.
    :return: A list of combined JSON data from all files.
    """
    combined_data = []
    counter = 0

    def fix_json_file(file_path):
        """
        Fixes a JSON file by adding brackets and commas where necessary.
        
        :param file_path: Path to the JSON file.
        :return: Fixed JSON content as a Python list or None if fixing fails.
        """
        with open(file_path, 'r', encoding='utf-8') as file:
            lines = file.readlines()

        # Add commas to the end of each line except the last
        lines = [line.strip() + ',' if i < len(lines) - 1 else line.strip()
                 for i, line in enumerate(lines)]

        # Wrap the content in brackets
        fixed_content = '[' + '\n'.join(lines) + ']'

        try:
            # Validate fixed content by attempting to parse it
            return json.loads(fixed_content)
        except json.JSONDecodeError as e:
            print(f"Failed to fix JSON in file {file_path}: {e}")
            return None

    # Walk through all directories and subdirectories
    for dirpath, _, filenames in os.walk(root_folder):
        for filename in filenames:
            if filename.endswith(".json"):  # Process only JSON files
                counter += 1
                file_path = os.path.join(dirpath, filename)
                with open(file_path, 'r', encoding='utf-8') as file:
                    try:
                        # Load JSON data and append to the list
                        data = json.load(file)
                        if isinstance(data, list):
                            combined_data.extend(data)
                        else:
                            combined_data.append(data)
                    except json.JSONDecodeError as e:
                        #print(f"Error decoding JSON in file {file_path}: {e}")
                        # Try fixing the JSON file
                        fixed_data = fix_json_file(file_path)
                        if fixed_data:
                            combined_data.extend(fixed_data)
                            #print(f"Fixed and processed file {file_path}.")
                        else:
                            print(f"Could not fix file {file_path}. Skipping.")

    print(f"Total JSON files processed: {counter}")

    return combined_data

from difflib import SequenceMatcher

def connect_old_and_new_data_from_spark(limit=10):
    """
    Connects old project data with new Spark data and returns the resulting combined array.

    :param limit: Limit for old project data loading.
    :return: Combined data array.
    """
    # Load old project data
    data = list(read_first_project_data(limit=limit))

    # Recursively load Spark data
    root_folder = "./extracted_datac"
    spark_data = filter_data(merge_json_files_recursive(root_folder))

    # Create a map for old data indexed by title (case-insensitive)
    old_data_map = {
        (item.get("Title") or "").strip().lower(): item for item in data if item.get("Title")
    }

    # Initialize counters
    combined_data = []
    exact_matches_count = 0
    similar_matches_count = 0

    def title_similarity(title1, title2):
        """
        Compares two titles and returns a similarity score between 0 and 1.
        """
        return SequenceMatcher(None, title1, title2).ratio()

    use_similarity = False
    simtresh = 0.7

    def flatten_data(doc):
        """
        Flattens the data, extracting the 'plant_data' dictionary to the top level.
        """
        if "plant_data" in doc and isinstance(doc["plant_data"], dict):
            flat_doc = {**doc, **doc.pop("plant_data")}
        else:
            flat_doc = doc
        try:
            flat_doc.pop("plant_data")
        except Exception as e:
            pass
        return flat_doc

    # Process Spark data
    for idx, spark_doc in enumerate(spark_data):
        # Get and normalize the Spark document's title
        spark_title = (spark_doc.get("title") or "").strip().lower()
        matched = False

        # Exact match
        if spark_title in old_data_map:
            old_doc = old_data_map.pop(spark_title)
            combined_doc = flatten_data({**old_doc, **spark_doc})
            combined_data.append(combined_doc)
            exact_matches_count += 1
            matched = True

        # Similarity-based match
        if use_similarity and not matched and spark_title:
            best_match_title = None
            best_match_score = 0

            for old_title in list(old_data_map.keys()):
                similarity_score = title_similarity(spark_title, old_title)
                if similarity_score > best_match_score and similarity_score >= simtresh:
                    best_match_title = old_title
                    best_match_score = similarity_score

            if best_match_title:
                old_doc = old_data_map.pop(best_match_title)
                combined_doc = flatten_data({**old_doc, **spark_doc})
                combined_data.append(combined_doc)
                similar_matches_count += 1
                matched = True

        # If no match, add flattened Spark data as-is
        if not matched:
            combined_data.append(flatten_data(spark_doc))

        # Debugging progress
        print(f"Processed {idx + 1}/{len(spark_data)}: Exact Matches = {exact_matches_count}, "
              f"Similar Matches = {similar_matches_count}")

    # Add remaining unmatched old data (flattened)
    for remaining_doc in old_data_map.values():
        combined_data.append(flatten_data(remaining_doc))
        #pass

    #combined_data.extend(old_data_map)

    # Print summary
    print(f"Number of old data entries: {len(data)}")
    print(f"Number of Spark data entries: {len(spark_data)}")
    print(f"Total combined data entries: {len(combined_data)}")
    print(f"Exact matches: {exact_matches_count}")
    print(f"Similarity-based matches: {similar_matches_count}")

    return combined_data



def main_get_input():
    """
    Parses a user input query into a query_dict with fields separated by spaces.
    :return: A dictionary where keys are fields and values are the search terms.
    """
    print("Enter your search query (format: field1:value1 field2:value2 ...):")
    print("Example: title:Nageia Water:Medium Maintenance:Low")
    user_input = input("Query: ").strip()
    
    # Initialize the query dictionary
    query_dict = {}

    # Parse input into field-value pairs
    for part in user_input.split():  # Split by space
        if ':' in part:  # Ensure the input follows the field:value format
            field, value = part.split(':', 1)  # Split at the first colon
            field = field.strip()
            value = value.strip()
            if field and value:  # Ensure both field and value are non-empty
                query_dict[field] = value

    print(f"Parsed query: {query_dict}")
    return query_dict

# Helper function: Validate individual plant data fields
def is_valid_plant_data(plant_data):
    """
    Validates and cleans plant data fields based on defined constraints.
    If a field doesn't meet the constraints, its value is set to None.
    
    :param plant_data: Dictionary of plant data fields.
    :return: Modified plant_data with invalid fields set to None.
    """
    if not isinstance(plant_data, dict):
        return plant_data  # Return as-is if it's not a dictionary
    
    # Define field constraints
    field_constraints = {
        "size": lambda x: isinstance(x, str) and len(x) <= 10,
        "habitat": lambda x: isinstance(x, str) and len(x) <= 50 and "==" not in x,
        "genus": lambda x: isinstance(x, str) and len(x) <= 50,
        "leafshape": lambda x: isinstance(x, str) and len(x) <= 50,
        "uses": lambda x: isinstance(x, str) and len(x) <= 200,
        "location": lambda x: isinstance(x, str) and len(x) <= 200,
        "authoryear": lambda x: isinstance(x, str) and len(x) <= 20,
        "family": lambda x: isinstance(x, str) and len(x) <= 50,
        "height": lambda x: isinstance(x, str) and len(x) <= 10,
    }

    # Validate each field and set invalid fields to None
    cleaned_data = {}
    for field, validate in field_constraints.items():
        value = plant_data.get(field)
        cleaned_data[field] = value if value is not None and validate(value) else None
    
    return cleaned_data


# Main function: Filter records based on plant data validity
def filter_data(spark_data):
    """
    Filters spark_data by cleaning plant_data and removing records 
    where all plant_data fields are None.
    
    :param spark_data: List of records, each containing 'title' and 'plant_data'.
    :return: Filtered list of records with valid plant_data.
    """
    def has_valid_plant_data(record):
        """
        Checks if a record's 'plant_data' contains any non-None fields.
        
        :param record: A dictionary containing a 'plant_data' dictionary.
        :return: True if any field in 'plant_data' is not None; False otherwise.
        """
        plant_data = record.get('plant_data')
        if not plant_data or not isinstance(plant_data, dict):
            return False
        return any(value is not None for value in plant_data.values())

    filtered_data = []
    for record in spark_data:
        if 'plant_data' in record:
            # Clean the plant_data fields
            record['plant_data'] = is_valid_plant_data(record['plant_data'])
            # Add to results if plant_data contains any valid fields
            if has_valid_plant_data(record):
                filtered_data.append(record)
    
    return filtered_data

def main():
    """
    Main function to handle optional indexing and searching.
    """
    initialize_lucene()
    index_dir = "plant_index1"  # Path to the Lucene index

    # Uncomment for manual interaction
    # print("\nOptions:\n1. Index Data\n2. Search Data\n3. Exit")
    # choice = input("Choose an option: ").strip()

    # For indexing
    print("Indexing data...")
    N = -1  # Set manually for how many records to index
    #data = list(connect_old_and_new_data_from_spark(limit=N)) 
    #create_index(data, index_dir)

    # For searching
    query_dict = {
        #"title": "Abelmoschus manihot",
        #"Water": "Medium",
        #"Maintenance": "Low",
        #"genus":"Glenea*",
        #"title":"*eti*"
        #"title":"Olive"
        #"title":"mint*",
        "leafshape":"*"
        #"uses": "*cooking*"
        #"title":"Lachnagrostis limitanea",
        #"genus": "Achillea"
        #"title": "abelmoschus"
    }

    #query_dict = main_get_input()

    search_index(query_dict, index_dir, n_results=50)

    # Recursively load Spark data
    #root_folder = "./extracted_datac"
    #spark_data = merge_json_files_recursive(root_folder)
    #sd = filter_data(spark_data)


    """
    print("------------------------------------------------------------")
    for plant in spark_data:
        if plant["plant_data"]["height"] != None:
            print(plant["plant_data"]["height"])

    #print(f"lenght: {len(spark_data)} with data:\n{spark_data}")
    """

if __name__ == "__main__":
    main()
