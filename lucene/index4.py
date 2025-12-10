#!/usr/bin/env python
# -*- coding: utf-8 -*-

INDEX_DIR = "tsv_index"

import sys, os, lucene, time
from datetime import datetime
import csv # <--- POTREBNÝ IMPORT

try:
    lucene.initVM(vmargs=['-Djava.awt.headless=true'])
    print("JVM inicializované.")
except Exception as e:
    # Ak bola už volaná, len ju preskočíme
    if "JVM is already initialized" not in str(e):
        raise

from java.nio.file import Paths
from org.apache.lucene.analysis.miscellaneous import LimitTokenCountAnalyzer
from org.apache.lucene.analysis.standard import StandardAnalyzer
# Importujeme StringField a LongField pre ukladanie a numeriku
from org.apache.lucene.document import Document, Field, FieldType, StringField, LongField
from org.apache.lucene.index import \
    FieldInfo, IndexWriter, IndexWriterConfig, IndexOptions
from org.apache.lucene.store import NIOFSDirectory
from org.apache.lucene.document import LongPoint, StoredField
# --- DEFINÍCIE POLÍ PRE LUCENE ---

# t_stored: Pre polia, ktoré chceme vracať (napr. ID, ale nechceme ich fulltextovo hľadať)
t_stored = FieldType()
t_stored.setStored(True)
t_stored.setTokenized(False)
t_stored.setIndexOptions(IndexOptions.DOCS) # Indexovať len pre existenciu

# t_fulltext: Pre polia, ktoré chceme fulltextovo hľadať (napr. name, style, genre)
t_fulltext = FieldType()
t_fulltext.setStored(True) # NEUKLADAJEME, len indexujeme
t_fulltext.setTokenized(True)
t_fulltext.setIndexOptions(IndexOptions.DOCS_AND_FREQS_AND_POSITIONS)

# --- DEFINÍCIE STĹPCOV Z TSV ---

# Všetky stĺpce v tvojom TSV (použité pre DictReader)
ALL_TSV_FIELDS = [
    'id', 'filename', 'name', 'author', 'date', 'style', 'series', 
    'genre', 'media', 'tags', 'externalurl', 'score',
    'caption', 'height_m', 'width_m', 'city', 'categories', 'default_sort', 'zaciatocne_info'
]

# Stĺpce, ktoré CHCEME indexovať pre fulltextové vyhľadávanie (t_fulltext)
FULLTEXT_FIELDS = [
    'name', 'author', 'style', 'series', 'genre', 'media', 'tags', 'caption', 'categories', 'default_sort', 'zaciatocne_info'
]

# Stĺpce, ktoré CHCEME indexovať ako presné reťazce a uložiť (StringField)
STRING_STORE_FIELDS = [
    'city'
]

# Stĺpce, ktoré CHCEME indexovať ako čísla a uložiť (LongField)
NUMERIC_STORE_FIELDS = [
    'year', 'height_m', 'width_m'
]

class IndexTSV(object):
    """Usage: python IndexTSV <path_to_tsv_file>"""

    def __init__(self, tsv_file_path, storeDir, analyzer):

        if not os.path.exists(storeDir):
            os.mkdir(storeDir)

        store = NIOFSDirectory(Paths.get(storeDir))
        analyzer = LimitTokenCountAnalyzer(analyzer, 1048576) 
        config = IndexWriterConfig(analyzer)
        config.setOpenMode(IndexWriterConfig.OpenMode.CREATE)
        writer = IndexWriter(store, config)

        print('indexing started...')
        self.indexDocs(tsv_file_path, writer)
        
        print('committing index...')
        writer.commit()
        writer.close()
        print('done')

    def indexDocs(self, tsv_file_path, writer):
        
        local_header = ALL_TSV_FIELDS
        record_count = 1
        
        try:
            with open(tsv_file_path, 'r', encoding='utf-8') as tsvfile:
                # Používame csv.reader na čítanie konzistentných riadkov
                csv_reader = csv.reader(tsvfile, delimiter='\t')
                
                # Preskočíme hlavičku
                next(csv_reader)
                
                for row_list in csv_reader:
                    
                    # Diagnostika potvrdila, že len(row_list) je teraz VŽDY 21
                    # Už nemusíme nič dopĺňať ani kontrolovať.
                         
                    row = dict(zip(local_header, row_list))
                    doc = Document()

                    # 1. KĽÚČOVÝ KROK: UNIKÁTNE ID (Číslo riadku)
                    doc.add(StringField("record_key", str(record_count), Field.Store.YES))
                    
                    # 2. FULLTEXTOVÉ POLIA
                    for field_name in FULLTEXT_FIELDS:
                        value = row.get(field_name)
                        if value and value.strip():
                            doc.add(Field(field_name, value, t_fulltext))

                    # 3. STRING POLIA
                    for field_name in STRING_STORE_FIELDS:
                         value = row.get(field_name)
                         if value and value.strip():
                             doc.add(StringField(field_name, value, Field.Store.YES))
                             
                    # 4. NUMERICKÉ / hybridné POLIA
                    for field_name in NUMERIC_STORE_FIELDS:
                        value_str = row.get(field_name)
                        if value_str and value_str.strip():
                            # 1️ Pokus o číslo
                            try:
                                value_float = float(value_str)
                                value_num = int(value_float)
                                if not (value_float == float('inf') or value_float == float('-inf') or value_float != value_float):
                                # iba platné číslo
                                    value_num = int(value_float)
                                    doc.add(LongPoint(field_name + "_num", value_num))
                                    doc.add(StringField(field_name + "_num", str(value_num), Field.Store.YES))
                            except ValueError:
                                pass  # nečíselná hodnota, číslo nepridáme
                            
                            # 2 Vždy uložíme presnú string hodnotu
                            doc.add(StringField(field_name + "_str", value_str, Field.Store.YES))

                                    
                    writer.addDocument(doc)
                    record_count += 1

        except Exception as e:
            print(f"An error occurred during indexing: {e}")
            
# --- MAIN SPÚŠŤACÍ BLOK ---

if __name__ == '__main__':

    if len(sys.argv) < 2:
        print(IndexTSV.__doc__)
        sys.exit(1)
    
    print('lucene', lucene.VERSION)
    
    start = datetime.now()
    base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    
    # Použijeme zadanú cestu k TSV súboru a uložíme index do INDEX_DIR
    IndexTSV(
        sys.argv[1], 
        os.path.join(base_dir, INDEX_DIR),
        StandardAnalyzer()
    )
    
    end = datetime.now()
    print("Total time:", end - start)
    try:
        from org.apache.lucene.index import DirectoryReader
        from org.apache.lucene.store import NIOFSDirectory

        # INDEX_DIR a base_dir musia byť definované globálne
        index_path = os.path.join(base_dir, INDEX_DIR)
        index_dir = NIOFSDirectory(Paths.get(index_path))

        if DirectoryReader.indexExists(index_dir):
            reader = DirectoryReader.open(index_dir)
            num_docs = reader.numDocs()
            print(f"\n--- Overenie Indexu ---")
            print(f"Index obsahuje {num_docs} dokumentov.")
            reader.close()
        else:
            print("Index nebol vytvorený alebo neexistuje.")

    except Exception as e:
        print(f"Chyba pri overovaní indexu: {e}")