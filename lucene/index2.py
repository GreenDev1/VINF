import lucene
import os
import pandas as pd
from java.io import File
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.document import Document, Field, TextField, StringField
from org.apache.lucene.index import IndexWriter, IndexWriterConfig
from org.apache.lucene.store import FSDirectory
from org.apache.lucene.util import Version

# Inicializácia JVM (musí byť spustená len raz)
# Ak sa kód spúšťa v Jupyter/konzole, môže byť potrebné reštartovať jadro
try:
    lucene.initVM(vmargs=['-Djava.awt.headless=true'])
    print("JVM inicializované.")
except Exception as e:
    print(f"Chyba pri inicializácii JVM: {e}")

# Cesta, kde bude index uložený
INDEX_DIR = os.path.join(output_dir, 'pylucene_index')
if not os.path.exists(INDEX_DIR):
    os.makedirs(INDEX_DIR)

# Použijeme TSF1 kľúče pre názov a autora, keďže sme ich zlúčili
TITLE_KEY = "name"
AUTHOR_KEY = "author"

# Analyzer pre full-textové polia
analyzer = StandardAnalyzer(Version.LUCENE_4_10_4)

def create_pylucene_index(df: pd.DataFrame, index_dir: str, analyzer: StandardAnalyzer):
    """Vytvorí PyLucene index z Pandas DataFrame."""
    
    if df.empty:
        print("Vstupný DataFrame je prázdny. Index nebol vytvorený.")
        return

    # 1. Nastavenie IndexWritera
    directory = FSDirectory.open(File(index_dir))
    config = IndexWriterConfig(Version.LUCENE_4_10_4, analyzer)
    config.setOpenMode(IndexWriterConfig.OpenMode.CREATE) # Prepísať existujúci index
    writer = IndexWriter(directory, config)
    
    print(f"Spúšťam indexovanie {len(df)} záznamov...")

    # 2. Iterovanie a pridávanie dokumentov
    for doc_id, row in df.iterrows():
        try:
            doc = Document()
            
            # --- INDEXOVANIE POLÍ ---
            
            # 1. Unikátny Identifikátor (napr. číslo riadku/index)
            # StringField: Uložený a Indexovaný, ALE NIE Analyzovaný (pre presnú zhodu)
            doc.add(StringField("doc_id", str(doc_id), Field.Store.YES))
            
            # 2. Názov Diela (Title)
            # TextField: Uložený, Indexovaný A Analyzovaný (pre full-textové vyhľadávanie)
            title = str(row.get(TITLE_KEY, "")).strip()
            if title:
                doc.add(TextField(TITLE_KEY, title, Field.Store.YES))
            
            # 3. Autor
            # TextField: Uložený, Indexovaný A Analyzovaný
            author = str(row.get(AUTHOR_KEY, "")).strip()
            if author:
                doc.add(TextField(AUTHOR_KEY, author, Field.Store.YES))
                
            # 4. Štýl a Médiá (Pridanie ďalších full-textových polí)
            # Môžeme ich uložiť LEN ako Indexované (Field.Store.NO), ak ich nepotrebujeme vypisovať
            style = str(row.get('style', "")).strip()
            if style:
                doc.add(TextField("style", style, Field.Store.YES))
                
            media = str(row.get('media', "")).strip()
            if media:
                doc.add(TextField("media", media, Field.Store.YES))
            
            # Pridanie dokumentu do indexu
            writer.addDocument(doc)
            
        except Exception as e:
            print(f"Chyba pri indexovaní riadku {doc_id}: {e}")
            continue

    # 3. Zatvorenie IndexWritera
    writer.commit()
    writer.close()
    print(f"\n Indexovanie dokončené. Celkom {writer.numDocs()} dokumentov.")
    directory.close()

# ----------------------------------------------------
# PREDPOKLAD: final_merged_df je DataFrame z predchádzajúceho kroku
# Váš kód načíta a zlúči dáta
# ----------------------------------------------------

# Predpoklad: DataFrame je už načítaný a zlúčený:
# final_merged_df = pd.read_csv(...) # Prípadne len pokračovanie kódu

# Spustenie funkcie na indexovanie:
# create_pylucene_index(final_merged_df, INDEX_DIR, analyzer)