import os

# --- CONFIGURATION (Matching the previous script's paths) ---
output_dir = r'D:\vinf\extracted_data'
input_tsv_file = os.path.join(output_dir, 'extracted_data.tsv')
output_tsv_file = os.path.join(output_dir, 'extracted_data_wurl.tsv')

# The column index for 'ExternalURL' in the TSV file.
# Based on the header "ID\tFilename\tName\tAuthor\tDate\tStyle\tSeries\tGenre\tMedia\tTags\tExternalURL" (11 columns)
# ExternalURL is the 11th column, which is index 10 (0-indexed).
EXTERNAL_URL_INDEX = 10
TAB_DELIMITER = '\t'

# --- MAIN EXECUTION ---
print(f"Starting data filtering from: {input_tsv_file}")
print(f"Filtered results will be saved to: {output_tsv_file}\n")

if not os.path.exists(input_tsv_file):
    print(f"ERROR: Input file not found: {input_tsv_file}")
    print("Please run 'extract_html_data.py' first to generate the source data.")
    exit(1)

filtered_count = 0
found_header = False

try:
    with open(input_tsv_file, 'r', encoding='utf-8') as infile, \
         open(output_tsv_file, 'w', encoding='utf-8') as outfile:

        # Process the file line by line
        for line in infile:
            # Check for the header line
            if not found_header:
                # Write the header to the new output file immediately
                outfile.write(line)
                found_header = True
                continue

            # Check if the line is just whitespace or empty
            if not line.strip():
                continue

            # Split the line by the tab delimiter
            # rstrip('\n') is used to remove the newline before splitting
            fields = line.rstrip('\n').split(TAB_DELIMITER)

            # Ensure the line has enough fields to check the ExternalURL column
            if len(fields) > EXTERNAL_URL_INDEX:
                external_url = fields[EXTERNAL_URL_INDEX].strip()

                # If the external_url field is NOT empty, write the record
                if external_url:
                    outfile.write(line)
                    filtered_count += 1
            else:
                # Optional: Print a warning if a data row is malformed
                print(f"Warning: Skipping malformed row with insufficient fields: {line.strip()[:50]}...")

    print(f"\nFiltering complete. Successfully copied {filtered_count} records to the new file.")
    print(f"Output file: {output_tsv_file}")

except Exception as e:
    print(f"\nAn unexpected error occurred during processing: {e}")
