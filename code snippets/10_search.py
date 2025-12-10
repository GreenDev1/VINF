import math
from collections import defaultdict
# File paths
posting_list_file = "posting_list.txt"
dictionary_file = "sorted_dictionary.txt"
file_id_name_file = "file_id_name.txt"

def load_dictionary(dictionary_file):
    """Load terms and their term IDs from the dictionary file."""
    term_to_id = {}
    with open(dictionary_file, 'r', encoding='utf-8', errors='replace') as file:
        for line in file:
            term, term_id = line.strip().split('\t')
            term_to_id[term] = int(term_id)
    #print(f"[DEBUG] Loaded dictionary: {len(term_to_id)} terms.")
    return term_to_id

def load_posting_list(posting_list_file):
    """Load posting list as a dictionary with term IDs as keys and document data as values."""
    posting_list = {}
    with open(posting_list_file, 'r', encoding='utf-8', errors='replace') as file:
        for line in file:
            parts = line.strip().split()  # Split by spaces
            term_id = int(parts[0])  # First element is the term ID
            
            # The rest are in the format "doc_id:term_freq"
            postings = parts[1:]  # Get the remaining elements
            for posting in postings:
                doc_id, term_freq = map(int, posting.split(':'))
                if term_id not in posting_list:
                    posting_list[term_id] = []
                posting_list[term_id].append((doc_id, term_freq))
    
    #print(f"[DEBUG] Loaded posting list: {len(posting_list)} terms with documents.")
    return posting_list

def load_file_ids(file_id_name_file):
    file_id_to_name = {}
    with open(file_id_name_file, 'r', encoding='utf-8', errors='replace') as file:
        for line in file:
            # Split on two tabs
            parts = line.strip().split('\t')
            if len(parts) == 3:  # Ensure there are exactly 3 parts: id, name, link
                file_id, file_name, link = parts
                file_id_to_name[int(file_id)] = (file_name, link)
    
    #print(f"[DEBUG] Loaded file IDs: {len(file_id_to_name)} files.")
    return file_id_to_name

def calculate_total_docs_and_doc_freq(posting_list):
    total_docs = set()  # Set to keep unique document IDs across all terms
    doc_freq = {}  # Dictionary to store document frequency for each term ID

    # Loop through each term and its postings list
    for term_id, postings in posting_list.items():
        # Set to track unique documents for this specific term_id
        unique_docs_for_term = set()

        # Add each document in postings to both the total set and term-specific set
        for doc_id, term_freq in postings:
            total_docs.add(doc_id)  # Add to total unique document count
            unique_docs_for_term.add(doc_id)  # Track unique documents for this term_id

        # Store the document frequency for this term_id
        doc_freq[term_id] = len(unique_docs_for_term)

    # Total document count is the size of the total_docs set
    return len(total_docs), doc_freq

def term_frequency_score(doc_id, term_id, term_freq, doc_scores, pi, pl):
    """Default scoring method: add term frequency."""
    if doc_id not in doc_scores:
        doc_scores[doc_id] = 0
    doc_scores[doc_id] += term_freq  # Sum of term frequencies as the score

def search(query, term_to_id, posting_list, file_id_to_name, scoring_function=term_frequency_score):
    included_terms, excluded_terms = query.get("include", []), query.get("exclude", [])

    # Step 1: Retrieve term IDs for included and excluded terms
    included_term_ids = [term_to_id[term] for term in included_terms if term in term_to_id]
    excluded_term_ids = [term_to_id[term] for term in excluded_terms if term in term_to_id]

    # Step 2: Gather all documents that contain all included terms
    candidate_docs = None
    for term_id in included_term_ids:
        if term_id in posting_list:
            docs_for_term = {doc_id for doc_id, _ in posting_list[term_id]}
            candidate_docs = docs_for_term if candidate_docs is None else candidate_docs.intersection(docs_for_term)

    # Step 3: Remove documents that contain any of the excluded terms
    for term_id in excluded_term_ids:
        if term_id in posting_list:
            docs_to_exclude = {doc_id for doc_id, _ in posting_list[term_id]}
            if candidate_docs is not None:
                candidate_docs.difference_update(docs_to_exclude)

    if not candidate_docs:
        print("[DEBUG] No candidate documents remaining after filtering.")
        return []
    
    total_docs, doc_freq = calculate_total_docs_and_doc_freq(posting_list)

    # Step 4: Calculate scores for the remaining documents using the provided scoring function
    doc_scores = {}
    for term_id in included_term_ids:
        if term_id in posting_list:
            for doc_id, term_freq in posting_list[term_id]:
                if doc_id in candidate_docs:
                    scoring_function(doc_id, term_id, term_freq, doc_scores, total_docs, doc_freq)

    # Step 5: Sort documents by score in descending order
    ranked_docs = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)

    # Step 6: Map document IDs to file names and return results
    results = []
    for doc_id, score in ranked_docs:
        try:
            file_info = file_id_to_name[doc_id]
            results.append((file_info, score))
        except KeyError:
            print(f"[DEBUG] KeyError: Document ID {doc_id} not found in file_id_to_name.")
            continue

    return results

def alternative_score(doc_id, term_id, term_freq, doc_scores, total_docs, doc_freq):
    # Calculate IDF for the term
    idf = math.log(total_docs / (1 + doc_freq[term_id]))
    tf_idf_score = term_freq * idf  # Calculate TF-IDF score

    # Accumulate the TF-IDF score
    if doc_id not in doc_scores:
        doc_scores[doc_id] = 0
    doc_scores[doc_id] += tf_idf_score

# Example query
def parse_query_string(query_string):
    """
    Parses a query string to separate terms to include and exclude.
    Terms with a '-' prefix are considered as excluded terms.
    """
    include_terms = []
    exclude_terms = []

    # Split the query by spaces and classify each term
    for term in query_string.split():
        if term.startswith("-"):
            exclude_terms.append(term[1:])  # Remove the '-' for the term itself
        else:
            include_terms.append(term)

    return {"include": include_terms, "exclude": exclude_terms}

# Load the data files
term_to_id = load_dictionary(dictionary_file)
posting_list = load_posting_list(posting_list_file)
file_id_to_name = load_file_ids(file_id_name_file)

# Querry string
query_string = "design fashion -blue"
query = parse_query_string(query_string)

# Execute search
results = search(query, term_to_id, posting_list, file_id_to_name)

print(f":####:Number of results: {len(results)}")
# Display results
for i, ((file_name, link), score) in enumerate(results[:10], start=1):
    print(f"{i}. Score: {score} {file_name} ({link})")

results = search(query, term_to_id, posting_list, file_id_to_name, scoring_function=alternative_score)

print(f":####:Number of results: {len(results)}")
# Display results
for i, ((file_name, link), score) in enumerate(results[:10], start=1):
    print(f"{i}. Score: {score} {file_name} ({link})")

