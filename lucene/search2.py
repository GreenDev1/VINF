#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys, os, lucene, csv
from java.nio.file import Paths
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.index import DirectoryReader
from org.apache.lucene.queryparser.classic import QueryParser, MultiFieldQueryParser
from org.apache.lucene.search import IndexSearcher
from org.apache.lucene.store import NIOFSDirectory
from org.apache.lucene.queryparser.classic import QueryParserBase, MultiFieldQueryParser


# --- KONFIGURÁCIA ---
INDEX_DIR = "tsv_index"

# Definícia hlavičiek (Musí byť rovnaká ako v indexeri!)
ALL_TSV_FIELDS = [
    'id', 'filename', 'name', 'author', 'date', 'style', 'series', 
    'genre', 'media', 'tags', 'externalurl', 'score', 'year', 'museum', 
    'city', 'm_height', 'm_width', 'categories', 'text'
]

# Polia, v ktorých budeme hľadať (ak používateľ nezadá konkrétne pole)
SEARCH_FIELDS = ['name', 'author', 'style', 'series', 'genre', 'media', 'tags', 'categories']

def load_tsv_data(tsv_path):
    """
    Načíta celý TSV súbor do slovníka pre rýchly prístup.
    Kľúč = 'record_key' (číslo riadku ako string "1", "2"...)
    Hodnota = Slovník s dátami celého riadku.
    """
    print(f"Načítavam dáta z TSV: {tsv_path} ...")
    data_map = {}
    record_count = 1
    
    try:
        with open(tsv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='\t')
            
            # Preskočíme hlavičku (tak ako v indexeri)
            next(reader)
            
            for row_list in reader:
                # Doplníme chýbajúce stĺpce pre konzistenciu (ak by nejaké boli)
                if len(row_list) < len(ALL_TSV_FIELDS):
                     row_list.extend([''] * (len(ALL_TSV_FIELDS) - len(row_list)))
                
                # Vytvoríme slovník pre tento riadok
                row_dict = dict(zip(ALL_TSV_FIELDS, row_list))
                
                # Uložíme pod číslom riadku (string), aby to sedelo s Lucene ID
                data_map[str(record_count)] = row_dict
                record_count += 1
                
        print(f"Načítaných {len(data_map)} záznamov do pamäte.")
        return data_map

    except Exception as e:
        print(f"Chyba pri načítavaní TSV: {e}")
        sys.exit(1)

def run_search(searcher, analyzer, tsv_data):
    """Hlavná vyhľadávacia slučka."""

    # Pre vyhľadávanie použijeme jedno pole (podobne ako vo vzore)
    DEFAULT_FIELD = "text" 
    # Ak pole 'text' v tvojom indexe neexistuje/je prázdne, zmeň na 'name'
    try:
        reader = searcher.getIndexReader()
    except AttributeError:
        # Ak getIndexReader neexistuje (nepravdepodobné v L10), toto bude zlyhanie
        # ale potrebujeme Reader, aby sme získali StoredFields.
        print("Chyba: IndexSearcher nemá getIndexReader(). Program nemôže pokračovať.")
        return

    stored_fields = reader.storedFields()
     
    while True:
        print("\n" + "="*40)
        # Používame tvoj vzor na výzvu
        print("Hit enter with no input to quit.")
        command = input("Query:") 
        
        if command == '':
            return

        query_str = command
        
        if not query_str.strip():
            continue

        try:
            # Používame QueryParser (podobne ako v tvojom vzore)
            parser = MultiFieldQueryParser(SEARCH_FIELDS, analyzer)
            
            # Aby sme sa vyhli chybe 'descriptor parse', používame najjednoduchší casting.
            query = QueryParserBase.parse(parser, str(query_str))
            
            print(f"Searching for: {query}")
            reader = searcher.getIndexReader()
            # Hľadáme do 50 výsledkov
            scoreDocs = searcher.search(query, 50).scoreDocs
            hits = scoreDocs
            print(f"{len(scoreDocs)} total matching documents.")

            for hit in hits:
                doc = stored_fields.document(hit.doc)                
                # Získame ID z Lucene indexu (record_key)
                record_key = doc.get("record_key")
                
                # Vytiahneme kompletné dáta z TSV slovníka
                full_data = tsv_data.get(record_key)
                
                # Výstup podobný tvojmu vzoru (path: doc.get("path") -> Názov, name: -> Autor, atď.)
                print(f"--- Výsledok (Skóre: {hit.score:.4f}, Riadok: {record_key}) ---")
                
                if full_data:
                    # Vypíšeme kľúčové informácie
                    print(f"  Názov:   {full_data.get('name')}")
                    print(f"  Autor:   {full_data.get('author')}")
                    print(f"  Rok:     {full_data.get('year')}")
                    print(f"  Štýl:    {full_data.get('style')}")
                else:
                    print(f"  CHYBA: Dáta pre riadok {record_key} sa nenašli v TSV mape.")
                print("-" * 20)

        except Exception as e:
            print(f"Chyba pri vyhľadávaní: {e}")

if __name__ == '__main__':
    # 1. Inicializácia JVM (Iba raz)
    lucene.initVM(vmargs=['-Djava.awt.headless=true', '-Dfile.encoding=UTF-8'])
    print('Lucene verzia:', lucene.VERSION)
    
    # Skontrolujeme argumenty
    if len(sys.argv) < 2:
        print("Použitie: python search.py <cesta_k_tsv_suboru>")
        sys.exit(1)

    tsv_path = sys.argv[1]
    base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    index_path = os.path.join(base_dir, INDEX_DIR)

    # 2. Načítanie TSV do pamäte (Slovník)
    tsv_data_map = load_tsv_data(tsv_path)

    # 3. Otvorenie Indexu
    if not os.path.exists(index_path):
        print(f"Index neexistuje v priečinku: {index_path}")
        sys.exit(1)

    directory = NIOFSDirectory(Paths.get(index_path))
    searcher = IndexSearcher(DirectoryReader.open(directory))
    analyzer = StandardAnalyzer()

    # 4. Spustenie vyhľadávania
    run_search(searcher, analyzer, tsv_data_map)