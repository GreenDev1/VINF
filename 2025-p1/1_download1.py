import requests
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET


# List of XML URLs
xml_urls = [
    #'https://www.wikiart.org/sitemap/paintings-1.xml',
    #'https://www.wikiart.org/sitemap/paintings-2.xml',
    'https://www.wikiart.org/sitemap/paintings-3.xml',
    'https://www.wikiart.org/sitemap/paintings-4.xml',
    'https://www.wikiart.org/sitemap/paintings-5.xml',
    'https://www.wikiart.org/sitemap/paintings-6.xml'
]

# File to store all the links
output_file = 'all_links.txt'

# Function to download and parse XML sitemaps
def download_and_extract_links(url):
    response = requests.get(url)
    print(url)
    if response.status_code == 200:
        
        sitemap_content = response.text
        sitemap_content = sitemap_content.replace('ï»¿', '')

        # Parse the XML content
        root = ET.fromstring(sitemap_content)

        # Define the namespace (from the XML: xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
        namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

        # Find all <loc> elements within the namespace
        sitemap_links = [loc.text for loc in root.findall('.//ns:loc', namespace)]

        return sitemap_links
    else:
        print(f"Failed to download {url}")
        return []

# Open the output file in append mode
with open(output_file, 'a') as file:
    for xml_url in xml_urls:
        print(f"Processing {xml_url}")
        links = download_and_extract_links(xml_url)
        # Write each link into the file
        for link in links:
            file.write(link + '\n')
        print(f"Added {len(links)} links from {xml_url}")