def sort_dictionary_file(input_file, output_file):
    """Sort a dictionary file alphabetically by terms."""
    term_to_id = []

    # Load the dictionary from the input file
    with open(input_file, 'r', encoding='utf-8', errors='replace') as file:
        for line in file:
            # Split the line by tab and strip whitespace
            term, term_id = line.strip().split('\t')
            term_to_id.append((term, term_id))

    # Sort the list of tuples by term (first element of each tuple)
    sorted_terms = sorted(term_to_id, key=lambda x: x[0])

    # Write the sorted terms back to the output file
    with open(output_file, 'w', encoding='utf-8') as file:
        for term, term_id in sorted_terms:
            file.write(f"{term}\t{term_id}\n")

# Specify the input and output file paths
input_file = "dictionary.txt"
output_file = "sorted_dictionary.txt"

# Sort the dictionary and save it to a new file
sort_dictionary_file(input_file, output_file)

print(f"Sorted dictionary saved to {output_file}.")
