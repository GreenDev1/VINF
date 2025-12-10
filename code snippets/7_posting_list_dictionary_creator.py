import re
from collections import defaultdict

# Initialize structures
term_to_id = {}
term_id_counter = 1
posting_list = defaultdict(lambda: defaultdict(int))

# Read and process the data
with open("normalized_data.tsv", "r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split('\t')
        
        # Skip the header or any lines without numeric IDs
        if not parts[0].isdigit():
            continue
        
        # Extract document ID and content
        doc_id = parts[0]
        document_content = ' '.join(parts[1:])

        # Tokenize and count term frequencies
        words = re.findall(r'\b\w+\b', document_content.lower())
        term_freq = defaultdict(int)
        
        for word in words:
            term_freq[word] += 1

        # Update posting list with term IDs and raw term frequencies
        for term, freq in term_freq.items():
            if term not in term_to_id:
                term_to_id[term] = term_id_counter
                term_id_counter += 1

            term_id = term_to_id[term]
            posting_list[term_id][doc_id] += freq

# Output to files
with open("dictionary.txt", "w", encoding="utf-8") as dict_file, open("posting_list.txt", "w", encoding="utf-8") as post_file:
    for term, term_id in sorted(term_to_id.items(), key=lambda x: x[1]):
        dict_file.write(f"{term}\t{term_id}\n")

    for term_id, docs in sorted(posting_list.items()):
        postings = " ".join(f"{doc_id}:{freq}" for doc_id, freq in docs.items())
        post_file.write(f"{term_id} {postings}\n")
