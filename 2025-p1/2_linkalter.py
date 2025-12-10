# File to modify
output_file = 'all_links.txt'

# Step 1: Read the contents of the file
with open(output_file, 'r') as file:
    links = file.readlines()  # Read all lines into a list

# Step 2: Remove the first four links
# Use slicing to create a new list without the first four links
updated_links = links[4:]  # Keep links from index 4 onward

# Step 3: Write the updated list back to the file
with open(output_file, 'w') as file:
    file.writelines(updated_links)  # Write the updated list back to the file

print(f"The first four links have been removed from {output_file}.")
