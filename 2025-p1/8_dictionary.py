import re
import os
from collections import defaultdict

# --- CONFIGURATION ---
output_dir = r'D:\vinf\extracted_data'
input_file = os.path.join(output_dir, 'normalized_data.tsv')
dictionary_file = os.path.join(output_dir, 'dictionary.txt')
posting_list_file = os.path.join(output_dir, 'posting_list.txt')

# Initialize structures
term_to_id = {}
term_id_counter = 1
posting_list = defaultdict(lambda: defaultdict(int))

print(f"Starting index build from: {input_file}")

# Read and process the data
try:
    with open(input_file, "r", encoding="utf-8") as f:
        # Skip the header line
        f.readline()
        
        for line in f:
            parts = line.strip().split('\t')
            
            # Check for minimum number of expected columns (at least ID and one data column)
            if len(parts) < 3 or not parts[0].isdigit():
                continue
            
            # Extract document ID
            doc_id = parts[0]
            
            # Extract content: Only fields from index 2 (Name) up to but not including index 10 (ExternalURL)
            # This ensures we index Name, Author, Date, Style, Series, Genre, Media, Tags (8 columns)
            document_content = ' '.join(parts[2:10])

            # Tokenize and count term frequencies
            # The data is already lowercased and normalized, so simple tokenization is sufficient
            words = re.findall(r'\b\w+\b', document_content)
            term_freq = defaultdict(int)
            
            for word in words:
                term_freq[word] += 1

            # Update posting list with term IDs and raw term frequencies
            for term, freq in term_freq.items():
                if term not in term_to_id:
                    term_to_id[term] = term_id_counter
                    term_id_counter += 1

                term_id = term_to_id[term]
                # Increment frequency for the term in this document
                posting_list[term_id][doc_id] += freq

    # Output to files
    print(f"Total unique terms found: {len(term_to_id)}")
    
    with open(dictionary_file, "w", encoding="utf-8") as dict_file, \
         open(posting_list_file, "w", encoding="utf-8") as post_file:
        
        # Write Dictionary (Term -> Term ID)
        for term, term_id in sorted(term_to_id.items(), key=lambda x: x[1]):
            dict_file.write(f"{term}\t{term_id}\n")

        # Write Posting List (Term ID -> Doc ID:Freq pairs)
        for term_id, docs in sorted(posting_list.items()):
            # Format: "doc_id:freq doc_id:freq ..."
            postings = " ".join(f"{doc_id}:{freq}" for doc_id, freq in docs.items())
            post_file.write(f"{term_id} {postings}\n")

    print(f"\nIndex built successfully.")
    print(f"Dictionary saved to: {dictionary_file}")
    print(f"Posting list saved to: {posting_list_file}")

except FileNotFoundError:
    print(f"\nERROR: File not found. Please ensure the path is correct: {input_file}")
except Exception as e:
    print(f"\nAn unexpected error occurred during index building: {e}")