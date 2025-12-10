import os
import html
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- CONFIGURATION ---
# Directory containing the files (Updated to the specific path you requested)
# Using a raw string (r'') handles backslashes correctly in Windows paths.
input_dir = r'D:\vinf\downloaded_html'

# Configure the maximum number of worker threads to use.
# Setting this too high can cause overhead, but 8 to 16 is usually good for I/O tasks.
# We use os.cpu_count() * 2 as a sensible default for I/O-bound work.
MAX_WORKERS = os.cpu_count() * 2 if os.cpu_count() else 8
# --- END CONFIGURATION ---


def process_file(filename, index, total_files):
    """Handles the reading, decoding, and writing of a single file."""
    
    file_path = os.path.join(input_dir, filename)
    progress_message = f"[{index}/{total_files}]"
    
    try:
        # Print progress start with file number
        print(f"{progress_message} -> Converting: {filename} (Processing...)")
        
        # Open the file and read its contents
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Decode the HTML entities (e.g., &quot; becomes ", &gt; becomes >)
        decoded_content = html.unescape(content)
        
        # Resave the decoded content, overwriting the original file
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(decoded_content)
        
        # Return success status
        return f"{progress_message} <- Complete: {filename}"

    except Exception as e:
        # Return error status
        return f"{progress_message} *** ERROR: Failed to process {filename}. Reason: {e} ***"


# --- MAIN EXECUTION ---

print(f"Starting parallel process using up to {MAX_WORKERS} threads to decode HTML entities in files at: {input_dir}\n")

# Check if the directory exists before proceeding
if not os.path.isdir(input_dir):
    print(f"ERROR: The directory was not found: {input_dir}")
    print("Please ensure the path is correct and the directory exists.")
    exit(1)

# 1. First, identify all target files
target_files = []
for filename in os.listdir(input_dir):
    # Only process files with .html or .txt extension
    if filename.lower().endswith((".html", ".txt")):
        target_files.append(filename)

total_files = len(target_files)
print(f"Found {total_files} eligible files to process.\n")


# 2. Use ThreadPoolExecutor for parallel processing
futures = []
with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    
    # Submit all file processing tasks to the executor
    for index, filename in enumerate(target_files, 1):
        future = executor.submit(process_file, filename, index, total_files)
        futures.append(future)

    # Print results as soon as they are completed (they finish out of order)
    for future in as_completed(futures):
        # The result of the future is the status string returned by process_file()
        print(future.result())

print("\nProcess finished. All eligible files have been processed.")