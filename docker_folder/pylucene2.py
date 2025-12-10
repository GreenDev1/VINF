import lucene
from lucene import Document, Field, IndexWriter, SimpleFSDirectory, StandardAnalyzer, IndexSearcher, Term
import os
import pandas as pd

# Initialize the Lucene environment
lucene.initVM()

# Path for the index directory
index_dir = '/app'

# Create an index directory
if not os.path.exists(index_dir):
    os.makedirs(index_dir)

# Define a function to create the index
def create_index(df):
    # Create a standard analyzer and an index writer
    analyzer = StandardAnalyzer()
    index = SimpleFSDirectory(lucene.File(index_dir))
    writer = IndexWriter(index, analyzer, True, IndexWriter.MaxFieldLength.UNLIMITED)

    for _, row in df.iterrows():
        doc = Document()

        # Add fields to the document
        doc.add(Field("Title", row["Title"], Field.Store.YES, Field.Index.ANALYZED))
        doc.add(Field("Author", row["Author"], Field.Store.YES, Field.Index.ANALYZED))
        doc.add(Field("Year", str(row["Year"]), Field.Store.YES, Field.Index.NOT_ANALYZED))  # Store as non-analyzed for exact matching
        doc.add(Field("Tags", row["Tags/Categories"], Field.Store.YES, Field.Index.ANALYZED))
        doc.add(Field("Style/Type", row["Style/Type"], Field.Store.YES, Field.Index.ANALYZED))

        # Add more fields as needed
        writer.addDocument(doc)

    # Commit the index
    writer.commit()
    writer.close()

# Load your merged dataset
merged_dataset_path = '/app/cleaned_dataset_final.tsv'
df = pd.read_csv(merged_dataset_path, sep='\t')

# Clean up any NaN or unwanted data
df.fillna("", inplace=True)

# Create the index
create_index(df)

# Function to search the index
def search_index(query_str):
    # Create an index searcher
    index_dir = '/app'
    directory = SimpleFSDirectory(lucene.File(index_dir))
    searcher = IndexSearcher(directory)

    # Create a query parser
    analyzer = StandardAnalyzer()
    parser = lucene.QueryParser("Title", analyzer)
    query = parser.parse(query_str)

    # Perform the search
    hits = searcher.search(query, 10)  # Get the top 10 results

    # Print the results
    print(f"Found {hits.totalHits} results for query: {query_str}")
    for i in range(hits.scoreDocs.length()):
        score_doc = hits.scoreDocs[i]
        doc = searcher.doc(score_doc.doc)
        print(f"Document {i+1}:")
        print(f"  Title: {doc.get('Title')}")
        print(f"  Author: {doc.get('Author')}")
        print(f"  Year: {doc.get('Year')}")
        print(f"  Tags: {doc.get('Tags')}")
        print(f"  Style/Type: {doc.get('Style/Type')}")
        print("="*50)

# Example search
search_index("abstract expressionism")
