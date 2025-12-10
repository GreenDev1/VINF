#!/usr/bin/env python
# -*- coding: utf-8 -*-

INDEX_DIR = "tsv_index" # Musí sedieť s indexovacím kódom

import sys, os, lucene, time
from java.nio.file import Paths

try:
    # Inicializácia JVM
    lucene.initVM(vmargs=['-Djava.awt.headless=true'])
    print("JVM inicializované pre vyhľadávanie.")
except Exception as e:
    if "JVM is already initialized" not in str(e):
        raise

# Importy potrebné pre vyhľadávanie
from org.apache.lucene.store import NIOFSDirectory
from org.apache.lucene.analysis.standard import StandardAnalyzer
from org.apache.lucene.queryparser.classic import QueryParser, MultiFieldQueryParser
from org.apache.lucene.index import DirectoryReader
from org.apache.lucene.search import IndexSearcher, TermQuery, BooleanQuery, BooleanClause 
from org.apache.lucene.document import LongPoint
# Import pre konverziu reťazcov
from java.lang import String as JString
from java.nio import StandardCharsets
# --- DEFINÍCIE POLÍ (MUSIA SEDIEŤ S INDEXOM) ---

# Polia, v ktorých sa primárne vyhľadáva Fulltext (zdedené z index kódu)
FULLTEXT_FIELDS = [
    'name', 'author', 'style', 'series', 'genre', 'media', 'tags', 'categories'
]

class SearchTSV(object):
    """Použitie: python SearchTSV.py <vyhľadávaný_text>"""

    def __init__(self, indexDir):
        
        # 1. Otvorenie indexu
        store = NIOFSDirectory(Paths.get(indexDir))
        self.reader = DirectoryReader.open(store)
        self.searcher = IndexSearcher(self.reader)
        self.analyzer = StandardAnalyzer()

        # 2. Nastavenie QueryParser pre fulltextové vyhľadávanie
        # MultiFieldQueryParser umožňuje vyhľadávať v rámci viacerých fulltextových polí naraz
        self.query_parser = MultiFieldQueryParser(
            FULLTEXT_FIELDS,
            self.analyzer
        )

    def __del__(self):
        """Uzatvorenie readera pri ukončení"""
        if hasattr(self, 'reader'):
            self.reader.close()

    def search(self, command, max_results=10):
        """
        Vykoná vyhľadávanie a vypíše výsledky.
        command: Vyhľadávací reťazec pre fulltextové polia.
        """
        
        print(f"\nVyhľadávanie: '{command}'")
        start = time.time()
        
        try:
            # 1. Zakódujeme Python reťazec do bajtov pomocou UTF-8
            bytes_array = command.encode('utf-8') 
            
            # 2. Prevedieme bajty na Java String pomocou JString(bajtové_pole, Charset)
            # Konštruktor String(byte[] bytes, Charset charset)
            java_query_string = JString(bytes_array, StandardCharsets.UTF_8)
            
            # 3. Parsovanie fulltextového dotazu
            query = self.query_parser.parse(java_query_string)
            
            # 2. Príklad pridania dodatočných filtrov (napr. pre pole 'year' alebo 'museum')
            
            # Príklad: Iba diela z múzea "Louvre" (StringField)
            # filter_museum = TermQuery(lucene.index.Term("museum", "Louvre"))
            # query_builder = BooleanQuery.Builder()
            # query_builder.add(query, BooleanClause.Occur.MUST)
            # query_builder.add(filter_museum, BooleanClause.Occur.FILTER)
            # final_query = query_builder.build()
            # print(f"Použitý dotaz: {final_query}")

            # Príklad: Diela z rokov 1900 až 2000 (LongField/Numeric)
            # filter_year = NumericRangeQuery.newLongRange("year", 1900, 2000, True, True)
            # query_builder = BooleanQuery.Builder()
            # query_builder.add(query, BooleanClause.Occur.MUST)
            # query_builder.add(filter_year, BooleanClause.Occur.FILTER)
            # final_query = query_builder.build()
            # print(f"Použitý dotaz: {final_query}")

            # Použijeme pôvodný fulltext dotaz, ak nie sú použité filtre
            query_builder = BooleanQuery.Builder()
            query_builder.add(query, BooleanClause.Occur.MUST)
            final_query = query
            
            # 3. Vykonanie vyhľadávania
            score_docs = self.searcher.search(final_query, max_results).scoreDocs
            hits = len(score_docs)
            
            # 4. Výpis výsledkov
            print(f"{hits} výsledkov nájdených za {time.time() - start:.4f} sekúnd.")
            
            for i, score_doc in enumerate(score_docs):
                doc_id = score_doc.doc
                doc = self.searcher.doc(doc_id)
                
                print("---")
                # record_key je v StringField.Store.YES
                print(f"#{i+1}: (Score: {score_doc.score:.3f}, Key: {doc.get('record_key')})") 
                
                # Zobrazenie fulltextových polí, kde sa hľadalo
                print(f"Názov: {doc.get('name')}")
                print(f"Autor: {doc.get('author')}")
                
                # Zobrazenie STRING_STORE_FIELDS
                if doc.get('museum'):
                     print(f"Múzeum/Mesto: {doc.get('museum')}, {doc.get('city')}")
                
                # Zobrazenie NUMERIC_STORE_FIELDS
                if doc.get('year'):
                     print(f"Rok: {doc.get('year')}")
            
            if hits == 0:
                 print("Žiadne výsledky pre Váš dotaz.")

        except Exception as e:
            print(f"Chyba pri vyhľadávaní: {e}")


# --- MAIN SPÚŠŤACÍ BLOK ---

if __name__ == '__main__':

    if len(sys.argv) < 2:
        print(SearchTSV.__doc__)
        # Príklad použitia
        print("\nPríklad: python SearchTSV.py \"Van Gogh\"") 
        sys.exit(1)
    
    # Zistíme absolútnu cestu k indexu
    base_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    index_path = os.path.join(base_dir, INDEX_DIR)
    
    if not os.path.exists(index_path):
        print(f"Chyba: Indexovací adresár '{index_path}' neexistuje.")
        print("Najprv spustite indexovací skript.")
        sys.exit(1)
        
    try:
        # Vytvoríme inštanciu triedy SearchTSV s cestou k indexu
        searcher = SearchTSV(index_path)
        
        # Vyhľadávaný reťazec
        query_string = " ".join(sys.argv[1:])
        
        # Vykonáme vyhľadávanie
        searcher.search(query_string, max_results=20) 
        
    except Exception as e:
        print(f"Chyba počas behu: {e}")