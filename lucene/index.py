# C:\LuceneProjekt\index.py

import os
import lucene
from org.apache.lucene.store import FSDirectory
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.index import IndexWriter, IndexWriterConfig
from org.apache.lucene.document import Document, Field, TextField, StringField
from java.nio.file import Paths

# 1. Inicializácia Lucene
# Musíte ju spustiť len raz
lucene.initVM(vmargs=['-Djava.awt.headless=true'])

# Cesta k priečinku, kde bude uložený Lucene index
INDEX_DIR = Paths.get("projekt/index") 
# Vo vnútri kontajnera: /app/projekt/index

# Cesta k zdrojovým dátam (ak by ste ich mali v súbore)
# DATA_PATH = "projekt/data.txt" 

# 2. Nastavenie Index Writera
analyzer = StandardAnalyzer()
config = IndexWriterConfig(analyzer)
# Vytvorí Index, ak neexistuje (alebo ho prepíše, ak existuje)
writer = IndexWriter(FSDirectory.open(INDEX_DIR), config)

print("Index Writer spustený.")

# 3. Pridanie dát do Indexu
# Zoznam vašich dokumentov (každý je Python slovník)
data_docs = [
    {'id': '1', 'title': 'Čo je Apache Lucene', 'body': 'Apache Lucene je vyhľadávacia knižnica v Jave.', 'date': '20251126'},
    {'id': '2', 'title': 'Implementácia Pylucene v Docker', 'body': 'Docker coady/pylucene zjednodušuje inštaláciu. Používa -v volume.', 'date': '20251126'},
    {'id': '3', 'title': 'Rýchle vyhľadávanie', 'body': 'Invertovaný index je kľúčom k rýchlosti vyhľadávania a relevancii.', 'date': '20251125'},
]

for doc_data in data_docs:
    doc = Document()
    
    # StringField: Indexuje, ale neanalyzuje. Použiteľné na ID a filtrovanie.
    doc.add(StringField("id", doc_data['id'], Field.Store.YES))
    
    # TextField: Indexuje A analyzuje. Použiteľné na obsah na vyhľadávanie.
    doc.add(TextField("title", doc_data['title'], Field.Store.YES))
    doc.add(TextField("body", doc_data['body'], Field.Store.YES))

    # Indexovanie dátumu, ak by ste chceli podľa neho filtrovať alebo radiť
    doc.add(StringField("date", doc_data['date'], Field.Store.YES)) 
    
    writer.addDocument(doc)
    print(f"Pridaný dokument ID: {doc_data['id']}")

# 4. Uzavretie Indexu
writer.commit() # Zabezpečí, že dáta sú uložené
writer.close() 

print(f"\nIndexovanie dokončené. Index je uložený v priečinku: {INDEX_DIR}")