import os
import re
import json
from lxml import etree
import xml.etree.ElementTree as ET

# Regex patterns
TITLE_REGEX = re.compile(r"\s*\|\s*[t,T]itle\s*=\s*(.+)")
ARTIST_REGEX = re.compile(r"\s*\|\s*[a,A]rtist\s*=\s*(.+)")
YEAR_REGEX = re.compile(r"\s*\|\s*[Y,y]ear\s*=\s*(.+)")
TYPE_PATTERN = re.compile(r"\s*\|\s*[T,t]ype\s*=\s*(.+)")
MEDIUM_PATTERN = re.compile(r"\s*\|\s*[M,m]edium\s*=\s*(.+)")
HEIGHT_M_PATTERN = re.compile(r"\s*\|\s*[H,h]eight_metric\s*=\s*(.+)")
WIDTH_M_PATTERN = re.compile(r"\s*\|\s*[W,w]idth_metric\s*=\s*(.+)")
HEIGHT_I_PATTERN = re.compile(r"\s*\|\s*[H,h]eight_imperial\s*=\s*(.+)")
WIDTH_I_PATTERN = re.compile(r"\s*\|\s*[W,w]idth_imperial\s*=\s*(.+)")
MUSEUM_PATTERN = re.compile(r"\s*\|\s*[M,m]useum\s*=\s*(.+)")
CITY_PATTERN = re.compile(r"\s*\|\s*[C,c]ity\s*=\s*(.+)")
CATEGORY_PATTERN = re.compile(r"\[\[[C,c]ategory:(.*?)\]\]")
TEXT_PATTERN = re.compile(r"}}\s*'''''[\s\S]*?(?=\n==)", re.MULTILINE)
DEFAULT_SORT_PATTERN = re.compile(r"\{\{DEFAULTSORT:(.*?)\}\}")

INFOBOX_REGEX = re.compile(r"{{\s*[i,I]nfobox\s+([a,A]rtwork|[p,P]ainting|[s,S]culpture)", re.DOTALL)
FULL_INFOBOX_REGEX = re.compile(r"{{\s*Infobox\s+(.*)", re.DOTALL)


def process_page(page_content):
    """
    Processes a single Wikipedia page using regex to extract relevant data.

    :param page_content: Text content of the page
    :return: A dictionary with extracted data
    """
    print(f"Processing page content (length: {len(page_content)} characters)...")

    if INFOBOX_REGEX.search(page_content):
        title_match = TITLE_REGEX.search(page_content)
        artist_match = ARTIST_REGEX.search(page_content)
        year_match = YEAR_REGEX.search(page_content)
        type_match = TYPE_PATTERN.search(page_content)
        medium_match = MEDIUM_PATTERN.search(page_content)
        height_m_match = HEIGHT_M_PATTERN.search(page_content)
        width_m_match = WIDTH_M_PATTERN.search(page_content)
        height_i_match = HEIGHT_I_PATTERN.search(page_content)
        width_i_match = WIDTH_I_PATTERN.search(page_content)
        museum_match = MUSEUM_PATTERN.search(page_content)
        city_match = CITY_PATTERN.search(page_content)
        default_sort_match = DEFAULT_SORT_PATTERN.search(page_content)

        # Extract categories (can be multiple)
        categories = CATEGORY_PATTERN.findall(page_content)

        # Extract text content using the multiline pattern
        text_match = TEXT_PATTERN.search(page_content)
        
        return {
            "title": title_match.group(1).strip() if title_match else None,
            "artist": artist_match.group(1).strip() if artist_match else None,
            "year": year_match.group(1).strip() if year_match else None,
            "type": type_match.group(1).strip() if type_match else None,
            "medium": medium_match.group(1).strip() if medium_match else None,
            "height_metric": height_m_match.group(1).strip() if height_m_match else None,
            "width_metric": width_m_match.group(1).strip() if width_m_match else None,
            "height_imperial": height_i_match.group(1).strip() if height_i_match else None,
            "width_imperial": width_i_match.group(1).strip() if width_i_match else None,
            "museum": museum_match.group(1).strip() if museum_match else None,
            "city": city_match.group(1).strip() if city_match else None,
            "categories": categories,
            "text": text_match.group(0).strip() if text_match else None,
            "default_sort": default_sort_match.group(1).strip() if default_sort_match else None,
            "deaf_text": page_content
        }
    return None


def save_to_json(output_dir, file_prefix, page_id, data):
    """
    Saves the extracted data to a JSON file, one file per page.

    :param output_dir: Directory to save JSON files
    :param file_prefix: Prefix for JSON filenames
    :param page_id: ID of the page (used in filename)
    :param data: Data to save as JSON
    """
    os.makedirs(output_dir, exist_ok=True)
    file_name = f"{file_prefix}_{page_id}.json"
    file_path = os.path.join(output_dir, file_name)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def parse_text_elements(input_path, output_dir, file_prefix):
    """
    Parses a Wikipedia XML dump and processes each <text> element individually.

    :param input_path: Path to the XML file
    :param output_dir: Directory to save output JSON files
    :param file_prefix: Prefix for output filenames
    """
    context = etree.iterparse(input_path, events=("start", "end"))
    text_id = 1
    total_texts = 0

    print("Starting extraction of <text> elements...")
    for event, elem in context:
        tag = elem.tag.split('}')[1]

        # Process only <text> elements
        if event == "end" and tag == "text":
            total_texts += 1

            # Get the text content
            text_content = elem.text or ""
            #print(f"Processing <text> element {total_texts}...")

            # Extract relevant information
            extracted_data = process_page(text_content)

            if extracted_data != None:
            # Save to JSON
                save_to_json(output_dir, file_prefix, text_id, extracted_data)
                print(f"<text> element {text_id} processed and saved.")
            text_id += 1

            # Clean up memory
            elem.clear()
            while elem.getprevious() is not None:
                del elem.getparent()[0]

    print(f"Extraction complete. Total <text> elements processed: {total_texts}.")
    del context

if __name__ == "__main__":
    # Paths
    print("start")
    input_path = "C:/Users/lubom/Downloads/enwiki-latest-pages-articles.xml/enwiki-latest-pages-articles.xml"
    output_dir = "output2/json_pages"
    file_prefix = "wiki_page"

    # Process the Wikipedia dump
    parse_text_elements(input_path, output_dir, file_prefix)

    print(f"Processing complete. JSON files saved to {output_dir}.")
