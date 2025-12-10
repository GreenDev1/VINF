import requests
import re

# List of XML URLs
xml_urls = [
    'https://www.wikiart.org/sitemap/paintings-1.xml',
    'https://www.wikiart.org/sitemap/paintings-2.xml',
    'https://www.wikiart.org/sitemap/paintings-3.xml',
    'https://www.wikiart.org/sitemap/paintings-4.xml',
    'https://www.wikiart.org/sitemap/paintings-5.xml',
    'https://www.wikiart.org/sitemap/paintings-6.xml'
]

# File to store all the links
output_file = 'all_links2.txt'

# Regex pattern to find <loc> elements and extract URLs
loc_pattern = re.compile(r'<loc>(.*?)</loc>')

# Function to download and extract links using regex
def download_and_extract_links(url):
    response = requests.get(url)
    
    if response.status_code == 200:
        # Get the content of the sitemap XML
        sitemap_content = response.text
        sitemap_content = sitemap_content.replace('ï»¿', '')  # Remove any BOM if present

        # Find all <loc> elements and extract URLs using regex
        sitemap_links = loc_pattern.findall(sitemap_content)

        return sitemap_links
    else:
        print(f"Failed to download {url}")
        return []

# Open the output file in append mode
with open(output_file, 'a') as file:
    for xml_url in xml_urls:
        print(f"Processing {xml_url}")
        links = download_and_extract_links(xml_url)
        
        # Write each extracted link into the file
        for link in links:
            file.write(link + '\n')
        
        print(f"Added {len(links)} links from {xml_url}")