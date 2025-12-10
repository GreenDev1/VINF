import os
import html

# Directory containing the HTML files
input_dir = 'downloaded_html'

# Iterate over all files in the directory
for filename in os.listdir(input_dir):
    # Only process files with .html extension (you can adjust based on your file type)
    if filename.endswith(".html") or filename.endswith(".txt"):
        file_path = os.path.join(input_dir, filename)
        
        # Open the file and read its contents
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Decode the HTML entities
        decoded_content = html.unescape(content)
        
        # Resave the decoded content to the same file (or you can write to a new one)
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(decoded_content)
        
        print(f"Processed and saved: {filename}")