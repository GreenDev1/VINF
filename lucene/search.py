# C:\LuceneProjekt\search.py

import os
import lucene
from org.apache.lucene.store import FSDirectory
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.index import DirectoryReader
from org.apache.lucene.queryparser.classic import QueryParser
from org.apache.lucene.search import IndexSearcher
from java.nio.file import Paths

# 1. Inicializácia Lucene a Cesta k Indexu
lucene.initVM(vmargs=['-Djava.awt.headless=true'])
INDEX_DIR = Paths.get("projekt/index") 

# 2. Inicializácia Searcher-a
reader = DirectoryReader.open(FSDirectory.open(INDEX_DIR))
searcher = IndexSearcher(reader)
analyzer = StandardAnalyzer()

# 3. Definovanie Hľadaného Pola
# Vyhľadávanie budeme robiť v tele dokumentu (field 'body')
field_to_search = "body" 

def search_index(query_string):
    print(f"\n-> Vyhľadávam: '{query_string}' v poli '{field_to_search}'")
    
    # 4. Vytvorenie a Spracovanie Dotazu (Query)
    # QueryParser preloží váš textový dotaz na objekt Lucene Query
    parser = QueryParser(field_to_search, analyzer)
    query = parser.parse(query_string)
    
    # 5. Vykonanie Vyhľadávania
    # Hľadáme maximálne 10 výsledkov
    hits = searcher.search(query, 10).scoreDocs 
    
    print(f"Nájdených výsledkov: {len(hits)}")
    
    for i, hit in enumerate(hits):
        doc = searcher.doc(hit.doc) # Získa dokument na základe ID
        
        # hit.score je relevancia (skóre)
        print(f"\nVýsledok #{i+1} (Skóre: {hit.score:.4f}):")
        print(f"  ID: {doc.get('id')}")
        print(f"  Titul: {doc.get('title')}")
        print(f"  Obsah: {doc.get('body')}")
        
    
# --- Hlavná časť skriptu ---
search_index("Lucene je knižnica") # Vyhľadáva aj so stop slovom 'je'
search_index("Docker zjednodušuje")
search_index("rýchlosť index")

# 6. Ukončenie
reader.close()
print("\nVyhľadávanie dokončené.")