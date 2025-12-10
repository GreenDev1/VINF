import os
import re

# --- CONFIGURATION ---
output_dir = r'D:\vinf\extracted_data'
# Input file (the one with the corrupted Filename)
input_file = os.path.join(output_dir, 'extracted_data_wurl.tsv')
# Output file for the cleaned and normalized data
output_file = os.path.join(output_dir, 'normalized_data2.tsv')

# Column indices to process
# From header: ID, Filename, Name, Author, Date, Style, Series, Genre, Media, Tags, ExternalURL
ID_INDEX = 0
FILENAME_INDEX = 1
EXTERNAL_URL_INDEX = 10
TAB_DELIMITER = '\t'

# --- FUNCTIONS ---

def clean_url(corrupted_url):
    """
    Converts the corrupted URL format (using underscores for separators)
    back into a standard web URL and removes the .html extension.
    """
    if not corrupted_url:
        return ""
    
    # 1. Convert the protocol separator: https___ -> https://
    # We use replace(old, new, 1) to ensure we only replace the FIRST occurrence.
    cleaned_url = corrupted_url.replace("___", "://", 1)
    
    # 2. Convert path separators: _ -> /
    # This assumes all other underscores were originally slashes.
    cleaned_url = cleaned_url.replace("_", "/")
    
    # 3. Remove the .html extension if it exists at the end
    if cleaned_url.endswith(".html"):
        cleaned_url = cleaned_url[:-5] # Removes the last 5 characters (".html")
    
    return cleaned_url

def normalize_text(text):
    """
    Cleans and standardizes text fields.
    """
    # Convert text to lowercase
    text = text.lower()

    # Replace dashes (-), dots (.), and commas (,) with spaces
    text = text.replace('-', ' ').replace('.', ' ').replace(',', ' ')

    # Remove quotes (") and parentheses ()
    text = text.replace('"', '').replace('(', '').replace(')', '')

    # Remove quotes (`) and (\, #)
    text = text.replace('`', '').replace('\'', '').replace('#', '')

    # Optional: If you want to remove any extra spaces
    text = re.sub(r'\s+', ' ', text).strip()

    return text

# --- MAIN EXECUTION ---
print(f"Starting normalization of: {input_file}")

if not os.path.exists(input_file):
    print(f"ERROR: Input file not found: {input_file}")
    exit(1)

try:
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:
        
        # Get the headers from the input file
        headers = infile.readline().strip()
        outfile.write(headers + '\n')  # Write the headers to the output file
        
        # Process each row
        for line in infile:
            if not line.strip():
                continue
                
            columns = line.rstrip('\n').split(TAB_DELIMITER)
            
            normalized_columns = []
            
            # Iterate through each column by its index
            for i, col in enumerate(columns):
                if i == ID_INDEX:
                    # Don't normalize the ID
                    normalized_columns.append(col)
                elif i == FILENAME_INDEX:
                    # 1. Repair the URL (DO NOT normalize it afterward)
                    repaired_url = clean_url(col)
                    normalized_columns.append(repaired_url)
                elif i == EXTERNAL_URL_INDEX:
                    # Don't normalize the ExternalURL
                    normalized_columns.append(col)
                else:
                    # Normalize all other text columns
                    normalized_columns.append(normalize_text(col))
            
            # Join the columns back together as a tab-separated row
            normalized_row = TAB_DELIMITER.join(normalized_columns)
            
            # Write the normalized row to the output file
            outfile.write(normalized_row + '\n')

    print(f"\nNormalization complete.")
    print(f"Cleaned data saved to: {output_file}")

except Exception as e:
    print(f"\nAn unexpected error occurred: {e}")