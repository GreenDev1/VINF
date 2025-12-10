INDEX_DIR = "/app"

import sys, os, lucene, time
from datetime import datetime

from java.nio.file import Paths
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.document import Document, Field, FieldType
from org.apache.lucene.index import IndexWriter, IndexWriterConfig, IndexOptions
from org.apache.lucene.store import NIOFSDirectory

class IndexFiles(object):
    """Usage: python IndexFiles <doc_directory>"""

    def __init__(self, root, storeDir, analyzer):

        if not os.path.exists(storeDir):
            os.mkdir(storeDir)

        store = NIOFSDirectory(Paths.get(storeDir))
        config = IndexWriterConfig(analyzer)
        config.setOpenMode(IndexWriterConfig.OpenMode.CREATE)
        writer = IndexWriter(store, config)

        print('indexing')
        self.indexDocs(root, writer)
        print('commit index',)
        writer.commit()
        writer.close()
        print('done')

    def indexDocs(self, root, writer):

        t1 = FieldType()
        t1.setStored(True)
        t1.setTokenized(False)
        t1.setIndexOptions(IndexOptions.DOCS_AND_FREQS)

        t2 = FieldType()
        t2.setStored(True)
        t2.setTokenized(True)
        t2.setIndexOptions(IndexOptions.DOCS_AND_FREQS_AND_POSITIONS)

        print(f"Reading and indexing TSV file from {root}")

        with open(root, "r", encoding="utf-8") as file:
            for line in file:
                fields = line.strip().split("\t")
                if len(fields) < 5:
                    continue  # Skip rows with insufficient data

                # Assuming the structure: Title, Author, Year, Other fields
                title, author, year, styletype, media = fields[:5]

                # Create a document for each row
                doc = Document()
                doc.add(Field("Title", title, t1))
                doc.add(Field("Author", author, t1))
                doc.add(Field("Year", year, t1))
                doc.add(Field("Style/Type", styletype, t2))
                doc.add(Field("Media", media, t2))

                # Add the document to the index
                writer.addDocument(doc)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(IndexFiles.__doc__)
        sys.exit(1)
    lucene.initVM(vmargs=['-Djava.awt.headless=true'])
    print('lucene', lucene.VERSION)
    start = datetime.now()

    base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    IndexFiles(sys.argv[1], os.path.join(base_dir, INDEX_DIR),
               StandardAnalyzer())

    end = datetime.now()
    print(end - start)
