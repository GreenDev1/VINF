import math
import os
from collections import defaultdict

# --- CONFIGURATION ---
base_dir = r'D:\vinf\extracted_data'
posting_list_file = os.path.join(base_dir, "posting_list.txt")
dictionary_file = os.path.join(base_dir, "sorted_dictionary.txt")
# The new source of truth for document info
normalized_data_file = os.path.join(base_dir, "normalized_data.tsv")

# Column indices in normalized_data.tsv
DOC_ID_COL = 0
DOC_FILENAME_COL = 1
DOC_NAME_COL = 2
# --- END CONFIGURATION ---


def load_dictionary(dictionary_file):
    """Load terms and their term IDs from the dictionary file."""
    term_to_id = {}
    print(f"Loading dictionary from {dictionary_file}...")
    try:
        with open(dictionary_file, 'r', encoding='utf-8', errors='replace') as file:
            for line in file:
                term, term_id = line.strip().split('\t')
                term_to_id[term] = int(term_id)
    except FileNotFoundError:
        print(f"ERROR: Dictionary file not found: {dictionary_file}")
        return None
    print(f"Loaded {len(term_to_id)} terms.")
    return term_to_id

def load_posting_list(posting_list_file):
    """Load posting list as a dictionary with term IDs as keys and document data as values."""
    posting_list = defaultdict(list)
    print(f"Loading posting list from {posting_list_file}...")
    try:
        with open(posting_list_file, 'r', encoding='utf-8', errors='replace') as file:
            for line in file:
                parts = line.strip().split()
                if not parts:
                    continue
                term_id = int(parts[0])
                
                postings = parts[1:]
                for posting in postings:
                    try:
                        doc_id, term_freq = map(int, posting.split(':'))
                        posting_list[term_id].append((doc_id, term_freq))
                    except ValueError:
                        print(f"Skipping malformed posting: {posting}")
    except FileNotFoundError:
        print(f"ERROR: Posting list file not found: {posting_list_file}")
        return None
    print(f"Loaded postings for {len(posting_list)} terms.")
    return posting_list

def load_document_mappings(tsv_file):
    """
    Loads document mappings (ID -> Name, Link) from the normalized_data.tsv file.
    This replaces the old load_file_ids() function.
    """
    doc_mappings = {}
    print(f"Loading document mappings from {tsv_file}...")
    try:
        with open(tsv_file, 'r', encoding='utf-8') as file:
            # Skip the header row
            file.readline()
            
            for line in file:
                parts = line.strip().split('\t')
                if not parts or not parts[DOC_ID_COL].isdigit():
                    continue
                
                try:
                    doc_id = int(parts[DOC_ID_COL])
                    file_name = parts[DOC_NAME_COL]
                    link = parts[DOC_FILENAME_COL] # The "Filename" column holds the URL
                    doc_mappings[doc_id] = (file_name, link)
                except IndexError:
                    print(f"Skipping malformed row in TSV: {line.strip()}")
    except FileNotFoundError:
        print(f"ERROR: Document data file not found: {tsv_file}")
        return None
    print(f"Loaded mappings for {len(doc_mappings)} documents.")
    return doc_mappings

def calculate_doc_stats(posting_list):
    """Calculates total docs and doc frequency for each term. Runs once."""
    total_docs = set()
    doc_freq = defaultdict(int)

    for term_id, postings in posting_list.items():
        # The number of postings IS the document frequency
        doc_freq[term_id] = len(postings)
        # Add all doc_ids from these postings to the set
        for doc_id, _ in postings:
            total_docs.add(doc_id)
    
    return len(total_docs), doc_freq

def term_frequency_score(doc_id, term_id, term_freq, doc_scores, total_docs, doc_freq):
    """Default scoring: add term frequency."""
    doc_scores[doc_id] += term_freq  # Sum of term frequencies

def tf_idf(doc_id, term_id, term_freq, doc_scores, total_docs, doc_freq):
    """Scoring function for TF-IDF."""
    # 
    # Calculate IDF for the term
    df = doc_freq.get(term_id, 0)
    idf = math.log(total_docs / (1 + df)) # Use 1+df to avoid division by zero
    
    # Calculate TF (raw frequency)
    tf = term_freq
    
    tf_idf_score = tf * idf
    
    # Accumulate the TF-IDF score
    doc_scores[doc_id] += tf_idf_score

def search(query, term_to_id, posting_list, doc_mappings, total_docs, doc_freq, scoring_function=term_frequency_score):
    """
    Performs a search for a given query, calculates scores, and returns ranked results.
    """
    included_terms, excluded_terms = query.get("include", []), query.get("exclude", [])

    # Step 1: Retrieve term IDs
    included_term_ids = [term_to_id[term] for term in included_terms if term in term_to_id]
    excluded_term_ids = [term_to_id[term] for term in excluded_terms if term in term_to_id]

    # Step 2: Gather candidate documents (intersection of all included terms)
    candidate_docs = None
    for term_id in included_term_ids:
        if term_id in posting_list:
            docs_for_term = {doc_id for doc_id, _ in posting_list[term_id]}
            if candidate_docs is None:
                candidate_docs = docs_for_term
            else:
                candidate_docs.intersection_update(docs_for_term)
        else:
            # If an included term is not in the index, no results are possible
            return []

    if candidate_docs is None:
        return [] # No included terms were found

    # Step 3: Remove documents that contain any of the excluded terms
    for term_id in excluded_term_ids:
        if term_id in posting_list:
            docs_to_exclude = {doc_id for doc_id, _ in posting_list[term_id]}
            candidate_docs.difference_update(docs_to_exclude)

    if not candidate_docs:
        return []

    # Step 4: Calculate scores for the remaining documents
    doc_scores = defaultdict(float) # Use float for TF-IDF
    for term_id in included_term_ids:
        if term_id in posting_list:
            for doc_id, term_freq in posting_list[term_id]:
                if doc_id in candidate_docs:
                    # Pass all necessary stats to the scoring function
                    scoring_function(doc_id, term_id, term_freq, doc_scores, total_docs, doc_freq)

    # Step 5: Sort documents by score
    ranked_docs = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)

    # Step 6: Map document IDs to file names and return results
    results = []
    for doc_id, score in ranked_docs:
        if doc_id in doc_mappings:
            file_info = doc_mappings[doc_id] # (file_name, link)
            results.append((file_info, score))
        else:
            print(f"[Warning] Doc ID {doc_id} found in index but not in document mappings.")

    return results

def parse_query_string(query_string):
    """
    Parses a query string (e.g., "art -france") into include/exclude lists.
    """
    include_terms = []
    exclude_terms = []
    
    # Normalize query: lowercase and split
    for term in query_string.lower().split():
        if term.startswith("-") and len(term) > 1:
            exclude_terms.append(term[1:])
        else:
            include_terms.append(term)
            
    return {"include": include_terms, "exclude": exclude_terms}

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    # Load all data files
    term_to_id = load_dictionary(dictionary_file)
    posting_list = load_posting_list(posting_list_file)
    doc_mappings = load_document_mappings(normalized_data_file)
    
    if not all([term_to_id, posting_list, doc_mappings]):
        print("\nERROR: One or more data files failed to load. Exiting.")
        exit(1)

    # Calculate document stats *once*
    total_docs, doc_freq = calculate_doc_stats(posting_list)
    
    print("\n--- Index successfully loaded. Ready to search. ---")
    print(f"Total documents: {total_docs} | Total unique terms: {len(term_to_id)}")

    # --- Interactive Search Loop ---
    while True:
        # Prompt for a query string from the user
        query_string = input("\nEnter your query (type 'exit' to quit): ")
        
        # Exit condition
        if query_string.lower() == "exit":
            print("Exiting search.")
            break

        # Parse the query string into included and excluded terms
        query = parse_query_string(query_string)
        print(f"Searching for: {query}")

        # --- Search 1: Term Frequency (Default) ---
        print("\n--- Results (Ranked by Term Frequency) ---")
        results_tf = search(query, term_to_id, posting_list, doc_mappings, total_docs, doc_freq)

        # Display the number of results
        print(f"Found {len(results_tf)} results.")

        # Display the top 10 results with the default scoring
        for i, ((file_name, link), score) in enumerate(results_tf[:10], start=1):
            print(f"{i}. [Score: {score:.2f}] {file_name}\n   ({link})")

        # --- Search 2: TF-IDF ---
        print("\n--- Results (Ranked by TF-IDF) ---")
        results_tfidf = search(query, term_to_id, posting_list, doc_mappings, total_docs, doc_freq, scoring_function=tf_idf)

        # Display the number of results
        print(f"Found {len(results_tfidf)} results.")

        # Display the top 10 results with TF-IDF scoring
        for i, ((file_name, link), score) in enumerate(results_tfidf[:10], start=1):
            print(f"{i}. [Score: {score:.4f}] {file_name}\n   ({link})")
        
        # Print a separator for clarity between searches
        print("\n" + "#" * 40 + "\n")

