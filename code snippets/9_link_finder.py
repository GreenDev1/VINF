import re
import os
from datetime import datetime

# Paths
file_id_name_path = "file_id_name.txt"
all_links_file = "all_links.txt"
downloaded_folder = "downloaded_html"
new_file_path = "updated_file_id_name.txt"  # New file to save updated content

# Step 1: Load and normalize all links from `all_links.txt`
with open(all_links_file, "r", encoding="utf-8") as f:
    all_links = [line.strip() for line in f]

# Map normalized links to original links
normalized_to_original = {
    re.sub(r'[\/:*?“<>|]', '_', link): link for link in all_links
}

# Step 2: Create a list to hold file info (name and last modification date)
file_info = []

# Get list of downloaded files with their last modification time
for downloaded_file in os.listdir(downloaded_folder):
    if downloaded_file.endswith('.html'):
        # Remove ".html" extension from filename and find the original link
        normalized_name = downloaded_file.replace(".html", "")
        original_link = normalized_to_original.get(normalized_name, "")

        # Get file last modification date
        file_path = os.path.join(downloaded_folder, downloaded_file)
        last_modified_time = os.path.getmtime(file_path)  # Get last modified time
        last_modified_date = datetime.fromtimestamp(last_modified_time)

        # Add file info if the link is found
        if original_link:
            file_info.append((original_link, last_modified_date))

# Step 3: Sort file info by last modification date
file_info.sort(key=lambda x: x[1])  # Sort by last modified date

# Step 4: Load existing content from file_id_name.txt and prepare to append
with open(file_id_name_path, "r", encoding="utf-8") as f:
    file_id_name_lines = f.readlines()

# Step 5: Create a new file with original links appended to the existing data
with open(new_file_path, "w", encoding="utf-8") as f:
    for idx, line in enumerate(file_id_name_lines):  # Keep the first line (header)
        f.write(line.strip())  # Write existing line
        if idx > 0 and idx - 1 < len(file_info):  # Check if there's a corresponding link (skip first line)
            original_link = file_info[idx - 1][0]  # Get the original link
            f.write(f"\t{original_link}\n")  # Append the original link in the same row
        else:
            f.write("\n")  # If no corresponding link, just add a newline

print(f"Original links have been appended to {new_file_path} in the order of last modification dates.")
