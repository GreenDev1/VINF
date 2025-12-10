import os
import re

# Directory containing HTML files
html_dir = 'downloaded_html'
# Output TSV file for extracted data
tsv_output_file = 'extracted_data.tsv'
# Output file for file ID and name
id_name_file = 'file_id_name.txt'

# Example regex patterns for extracting fields (these need to be adjusted based on your HTML structure)
name_regex = re.compile(r'<article.*?>\s*<h3>(.*?)</h3>')  # Modify this regex to match your actual name pattern
author_regex = re.compile(r'<h5\s+itemprop=\"creator\".*?>\s*<span\s+itemprop=\"name\">\s*<a.*?>(.*?)</a>')  # Example for author
date_regex = re.compile(r'<span\s+itemprop=\"dateCreated\">(.*?)<\/span>')  # Example for date
style_regex = re.compile(r'<s>Style:<\/s>\s*<span\s?>\s*<a\s+target=\"_self\".*?>(.*?)<\/a>')  # Example for style
series_regex = re.compile(r'<s>Series:<\/s>\s*<a\s+target=\"_self\".*?>(.*?)<\/a>')
genre_regex = re.compile(r'<s>Genre:<\/s>\s*<span\s?>\s*<a\s+target=\"_self\".*?><span\s*itemprop=\"genre\">(.*?)<\/span>')
media_regex = re.compile(r'<a\s?target=\"_self\"\s?href=\"/en/paintings-by-media/.*?\">(.*?)<\/a>')  # Example for media (multiple values)
tags_regex = re.compile(r'<a target=\"_self\" class=\"tags-cheaps__item__ref\" href=\"/en/tag/.*?\">\s*(.*?)\s*</a>')  # Example for tags (multiple values)

# Function to extract data using regex
def extract_data_from_html(file_content):
    name = re.search(name_regex, file_content).group(1) if re.search(name_regex, file_content) else ''
    author = re.search(author_regex, file_content).group(1) if re.search(author_regex, file_content) else ''
    date = re.search(date_regex, file_content).group(1) if re.search(date_regex, file_content) else ''
    
    # Multiple values (e.g., media and tags)
    style = ', '.join(re.findall(style_regex, file_content))  # Join multiple values with commas
    series = ', '.join(re.findall(series_regex, file_content)) 
    genre = ', '.join(re.findall(genre_regex, file_content))  
    media = ', '.join(re.findall(media_regex, file_content))  
    tags = ', '.join(re.findall(tags_regex, file_content))  

    return name, author, date, style, series, genre, media, tags

# Initialize TSV file with headers
with open(tsv_output_file, 'w', encoding='utf-8') as tsv_file:
    tsv_file.write("ID\tName\tAuthor\tDate\tStyle\tSeries\tGenre\tMedia\tTags\n")

# Initialize ID-Name file
with open(id_name_file, 'w', encoding='utf-8') as id_file:
    id_file.write("ID\tName\n")

# Iterate over HTML files in the directory
file_id = 1
for filename in os.listdir(html_dir):
    if filename.endswith(".html"):  # Ensure we're processing only HTML files
        file_path = os.path.join(html_dir, filename)
        
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Extract data from the file
        name, author, date, style, series, genre, media, tags = extract_data_from_html(content)
        
        # Write extracted data to TSV file
        with open(tsv_output_file, 'a', encoding='utf-8') as tsv_file:
            tsv_file.write(f"{file_id}\t{name}\t{author}\t{date}\t{style}\t{series}\t{genre}\t{media}\t{tags}\n")
        
        # Write file ID and name to the correction file
        with open(id_name_file, 'a', encoding='utf-8') as id_file:
            id_file.write(f"{file_id}\t{name}\n")
        
        print(f"Processed {filename} with ID {file_id}")
        file_id += 1
