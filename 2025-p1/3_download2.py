import requests
import os
import time
import re

# File containing the links
output_file = 'all_links.txt'

# Directory to save the downloaded HTML files
# PÔVODNÁ CHYBA: Premenná tu bola nazvaná 'input_dir', ale kód používal 'save_directory'. 
# Opravené, aby sa správne volala 'save_directory' s vašou cestou:
save_directory = r'D:\vinf\downloaded_html'

# Používa premennú 'save_directory'
os.makedirs(save_directory, exist_ok=True)  # Create the directory if it doesn't exist

# Load the links from the file
with open(output_file, 'r') as file:
    links = file.read().splitlines()  # Read all links into a list

# Function to sanitize the filename
def sanitize_filename(link):
    # Replace characters that are not allowed in filenames
    return re.sub(r'[\/:*?"<>|]', '_', link)

# Function to download HTML from a link
def download_html(link):
    try:
        print(f"Downloading {link}...")
        response = requests.get(link)
        
        if response.status_code == 200:
            # Sanitize the link to create a valid filename
            filename = sanitize_filename(link) + '.html'
            
            # Používa premennú 'save_directory' pre kompletnú cestu
            full_path = os.path.join(save_directory, filename)
            
            # Save the HTML content to a file
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(response.text)
            
            print(f"Saved: {full_path}")
        else:
            print(f"Failed to download {link}. Status code: {response.status_code}")

    except Exception as e:
        print(f"Error downloading {link}: {e}")

# Function to manage the downloading process
def download_links(links):
    start_index = 0  # Start from the first link
    # Load the last downloaded index from a file if it exists
    if os.path.exists('last_downloaded_index.txt'):
        with open('last_downloaded_index.txt', 'r') as index_file:
            start_index = int(index_file.read().strip())
    
    for index in range(start_index, len(links)):
        download_html(links[index])

        # Save the last downloaded index
        with open('last_downloaded_index.txt', 'w') as index_file:
            index_file.write(str(index))
        
        # Sleep for a while to avoid overloading the server (adjust as needed)
        # time.sleep(1)  # Sleep for 2 seconds between downloads

# Start downloading the links
download_links(links)