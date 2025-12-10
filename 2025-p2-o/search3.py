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
from org.apache.lucene.index import StoredFieldVisitor
from org.apache.lucene.index import LeafReaderContext, StoredFields
from org.apache.lucene.search import Query, BooleanQuery, BooleanClause
from org.apache.lucene.document import LongPoint, StoredField
from java.lang import Integer


# --- KONFIGURÁCIA ---
INDEX_DIR = "tsv_index"

# Definícia hlavičiek (Musí byť rovnaká ako v indexeri!)
ALL_TSV_FIELDS = [
    'id', 'filename', 'name', 'author', 'date', 'style', 'series', 
    'genre', 'media', 'tags', 'externalurl', 'score',
    'caption', 'height_m', 'width_m', 'city', 'categories', 'default_sort', 'zaciatocne_info'
]

# Polia, v ktorých budeme hľadať (ak používateľ nezadá konkrétne pole)
SEARCH_FIELDS = ['name', 'author', 'style', 'series', 'genre', 'media', 'tags', 'caption', 'city', 'categories', 'default_sort', 'zaciatocne_info']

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

def build_numeric_query(field_name, min_val=None, max_val=None):
    """
    Vráti Lucene query pre LongPoint polia.
    min_val/max_val môžu byť int alebo None (bez limitu).
    """
    if min_val is None:
        min_val = -9223372036854775808  # Long.MIN_VALUE
    if max_val is None:
        max_val = 9223372036854775807   # Long.MAX_VALUE
    return LongPoint.newRangeQuery(field_name, min_val, max_val)

def get_document(searcher, docID):
    reader = searcher.getIndexReader()
    leaves = reader.leaves()
    for leaf in leaves:
        doc_base = leaf.docBase
        leaf_reader = leaf.reader()
        if docID >= doc_base and docID < doc_base + leaf_reader.maxDoc():
            local_doc_id = docID - doc_base
            # tu používame Java StoredFields priamo
            return leaf_reader.document(local_doc_id)  # funguje iba cez Java API

def run_search(searcher, analyzer, tsv_data):  
    parser = MultiFieldQueryParser(SEARCH_FIELDS, analyzer)  

    while True:
        query_str = input("\nQuery (enter pre ukončenie): ").strip()
        if not query_str:
            break

        # Príklad vstupu pre čísla: "year:2000-2010" alebo "m_height:150-200"
        numeric_filters = []
        text_query_str = query_str

        # Parsovanie jednoduchého rozsahu pre čísla (rok, výška, šírka)
        import re
        matches = re.findall(r'(\w+):(\d+)-(\d+)', query_str)
        for m in matches:
            field, start, end = m
            numeric_filters.append(build_numeric_query(field + "_num", int(start), int(end)))
            # Odstránime tieto filtre zo vstupu pre text query
            text_query_str = text_query_str.replace(f"{field}:{start}-{end}", "")

        try:
            # Text query
            text_query = QueryParserBase.parse(parser, text_query_str) if text_query_str.strip() else None

            # Kombinovanie s numerickými filtrami
            if numeric_filters:
                bq_builder = BooleanQuery.Builder()
                if text_query:
                    bq_builder.add(text_query, BooleanClause.Occur.MUST)
                for nq in numeric_filters:
                    bq_builder.add(nq, BooleanClause.Occur.MUST)
                final_query = bq_builder.build()
            else:
                final_query = text_query

            if final_query is None:
                print("Nezadaný platný dotaz.")
                continue

            hits = searcher.search(final_query, 10).scoreDocs
            print(f"{len(hits)} výsledkov nájdených.")

            MAX_LEN_FIELDS = ['caption', 'tags', 'name', 'author', 'style', 'series', 'genre', 'media', 'city', 'categories', 'default_sort', 'zaciatocne_info']
            MAX_LEN = 70
            
            for hit in hits:
                record_key = str(hit.doc + 1)
                full_data = tsv_data.get(record_key)

                print(f"--- Výsledok (Riadok: {record_key}, Skóre: {hit.score:.4f}) ---")
                if full_data:
                    # Vypíšeme len polia, ktoré majú hodnotu
                    
                    for k, v in full_data.items():
                        if v and v.strip()  and k != 'score':
                            # filename necháme celý
                            if k == 'filename':
                                display_value = v
                            # ostatné polia skrátime
                            elif k in MAX_LEN_FIELDS and len(v) > MAX_LEN:
                                display_value = v[:MAX_LEN] + "…"
                            else:
                                display_value = v
                            print(f"  {k}: {display_value}")

                else:
                    print("  CHYBA: Dáta nenájdené v TSV mape.")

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