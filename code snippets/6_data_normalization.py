import re

# Input file containing the original data
input_file = 'extracted_data.tsv'

# Output file where the normalized data will be saved
output_file = 'normalized_data.tsv'

# Function to normalize the text
def normalize_text(text):
    # Convert text to lowercase
    text = text.lower()

    # Replace dashes (-) and dots (.) with spaces
    text = text.replace('-', ' ').replace('.', ' ').replace(',', ' ')

    # Remove quotes (") and parentheses ()
    text = text.replace('"', '').replace('(', '').replace(')', '')

    # Remove quotes (`) and (\, #)
    text = text.replace('`', '').replace('\'', '').replace('#', '')

    # Optional: If you want to remove any extra spaces
    text = re.sub(r'\s+', ' ', text).strip()

    return text

# Read the input file, normalize the text, and write to a new output file
with open(input_file, 'r', encoding='utf-8') as infile, open(output_file, 'w', encoding='utf-8') as outfile:
    # Get the headers from the input file
    headers = infile.readline().strip()
    outfile.write(headers + '\n')  # Write the headers to the output file
    
    # Process each row
    for line in infile:
        columns = line.strip().split('\t')
        
        # Normalize each column of text
        normalized_columns = [normalize_text(col) for col in columns]
        
        # Join the columns back together as a tab-separated row
        normalized_row = '\t'.join(normalized_columns)
        
        # Write the normalized row to the output file
        outfile.write(normalized_row + '\n')

print(f"Data normalized and saved to {output_file}")
