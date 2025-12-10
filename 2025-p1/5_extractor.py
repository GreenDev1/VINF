import os
import re
import uuid
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- CONFIGURATION ---
# Directory containing HTML files (Fixed path)
html_dir = r'D:\vinf\downloaded_html'

# Output directory for TSV and ID files
output_dir = r'D:\vinf\extracted_data'

# Output file paths
tsv_output_file = os.path.join(output_dir, 'extracted_data.tsv')
id_name_file = os.path.join(output_dir, 'file_id_name.txt')

# Configure the maximum number of worker threads.
# We use os.cpu_count() * 2 as a sensible default for I/O-bound work.
MAX_WORKERS = os.cpu_count() * 2 if os.cpu_count() else 8
# --- END CONFIGURATION ---


# Example regex patterns for extracting fields (including the new URL)
name_regex = re.compile(r'<article.*?>\s*<h3>(.*?)</h3>')
author_regex = re.compile(r'<h5\s+itemprop=\"creator\".*?>\s*<span\s+itemprop=\"name\">\s*<a.*?>(.*?)</a>')
date_regex = re.compile(r'<span\s+itemprop=\"dateCreated\">(.*?)<\/span>')
style_regex = re.compile(r'<s>Style:<\/s>\s*<span\s?>\s*<a\s+target=\"_self\".*?>(.*?)<\/a>')
series_regex = re.compile(r'<s>Series:<\/s>\s*<a\s+target=\"_self\".*?>(.*?)<\/a>')
genre_regex = re.compile(r'<s>Genre:<\/s>\s*<span\s?>\s*<a\s+target=\"_self\".*?><span\s*itemprop=\"genre\">(.*?)<\/span>')
media_regex = re.compile(r'<a\s?target=\"_self\"\s?href=\"/en/paintings-by-media/.*?\">(.*?)<\/a>')
tags_regex = re.compile(r'<a target=\"_self\" class=\"tags-cheaps__item__ref\" href=\"/en/tag/.*?\">\s*(.*?)\s*</a>')

# New extraction field: External URL
external_url_regex = re.compile(r'<a\s+class="truncate\s+external"\s+target="_blank"\s+href="(https?://[^"]+)">')


# Function to extract data using regex
def extract_data_from_html(file_content):
    """Extracts all defined fields from a single HTML file content."""
    
    # Simple single-value extractions
    name = re.search(name_regex, file_content).group(1).strip() if re.search(name_regex, file_content) else ''
    author = re.search(author_regex, file_content).group(1).strip() if re.search(author_regex, file_content) else ''
    date = re.search(date_regex, file_content).group(1).strip() if re.search(date_regex, file_content) else ''
    
    # New URL extraction (should only find one)
    external_url = re.search(external_url_regex, file_content).group(1).strip() if re.search(external_url_regex, file_content) else ''
    
    # Multiple values joined with ', '
    style = ', '.join([s.strip() for s in re.findall(style_regex, file_content)])
    series = ', '.join([s.strip() for s in re.findall(series_regex, file_content)])
    genre = ', '.join([s.strip() for s in re.findall(genre_regex, file_content)])
    media = ', '.join([s.strip() for s in re.findall(media_regex, file_content)])
    tags = ', '.join([s.strip() for s in re.findall(tags_regex, file_content)])
    
    return name, author, date, style, series, genre, media, tags, external_url

# We use a lock because multiple threads will be writing to the same file simultaneously
file_write_lock = threading.Lock()


def process_file(filename, file_id, total_files):
    """
    Handles the extraction and writing for a single file, intended for
    parallel execution. Returns a single status string.
    """
    
    file_path = os.path.join(html_dir, filename)
    progress_message = f"[{file_id}/{total_files}]"
    
    try:
        # 1. Read the file content
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # 2. Extract data
        name, author, date, style, series, genre, media, tags, external_url = extract_data_from_html(content)
        
        # 3. Write extracted data to the output files (must be locked)
        with file_write_lock:
            # Write extracted data to TSV file
            with open(tsv_output_file, 'a', encoding='utf-8') as tsv_file:
                # Filename is added here as the second value
                tsv_file.write(
                    f"{file_id}\t{filename}\t{name}\t{author}\t{date}\t{style}\t{series}\t{genre}\t{media}\t{tags}\t{external_url}\n"
                )
            
            # Write file ID and name to the correction file (no change here)
            with open(id_name_file, 'a', encoding='utf-8') as id_file:
                id_file.write(f"{file_id}\t{name}\n")
        
        # Return success status (single print message per file)
        return f"{progress_message} Successfully processed: {filename}"

    except Exception as e:
        # Return error status (single print message per file)
        return f"{progress_message} *** ERROR processing {filename}. Reason: {e} ***"


# --- MAIN EXECUTION ---

# 0. Setup: Ensure output directory exists and write headers
os.makedirs(output_dir, exist_ok=True)
print(f"Extraction results will be saved to: {output_dir}\n")


if not os.path.isdir(html_dir):
    print(f"ERROR: The input directory was not found: {html_dir}")
    print("Please ensure the path is correct and the directory exists.")
    exit(1)

# 1. Identify all target files
target_files = []
for filename in os.listdir(html_dir):
    if filename.lower().endswith(".html"):
        target_files.append(filename)

total_files = len(target_files)
print(f"Found {total_files} HTML files to process.\n")

if total_files == 0:
    print("No HTML files found. Exiting.")
    exit(0)

# 2. Initialize output files with headers (sequential operation, must be done first)
with open(tsv_output_file, 'w', encoding='utf-8') as tsv_file:
    # FILENAME header added
    tsv_file.write("ID\tFilename\tName\tAuthor\tDate\tStyle\tSeries\tGenre\tMedia\tTags\tExternalURL\n")

with open(id_name_file, 'w', encoding='utf-8') as id_file:
    id_file.write("ID\tName\n")
    
print("Starting parallel data extraction...")

# 3. Use ThreadPoolExecutor for parallel processing
futures = []
# We use a mapping of file_id to filename to ensure proper sequential file_id assignment
file_id_map = {i + 1: filename for i, filename in enumerate(target_files)}

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    
    # Submit all file processing tasks to the executor
    for file_id, filename in file_id_map.items():
        # Pass the filename, its assigned sequential ID, and the total count
        future = executor.submit(process_file, filename, file_id, total_files)
        futures.append(future)

    # Print results as soon as they are completed (they finish out of order)
    for future in as_completed(futures):
        # The result of the future is the status string returned by process_file()
        print(future.result())

print("\nProcess finished. Data extraction complete.")
print(f"Results saved to: {tsv_output_file} and {id_name_file}")