import csv
import sys
import os

# --- Nastavenie ---
EXPECTED_COLUMNS = 19

# Všetky stĺpce v tvojom TSV (len pre určenie očakávanej dĺžky)
ALL_TSV_FIELDS = [
    'id', 'filename', 'name', 'author', 'date', 'style', 'series', 
    'genre', 'media', 'tags', 'externalurl', 'score',
    'city', 'caption', 'm_height', 'm_width', 'categories', 'default_sort', 'zaciatocne_info'
]
if len(ALL_TSV_FIELDS) != EXPECTED_COLUMNS:
    print(f"ERROR: Nesúhlasí dĺžka hlavičky. Očakávané: {EXPECTED_COLUMNS}, Skutočné: {len(ALL_TSV_FIELDS)}")
    sys.exit(1)


def diagnose_tsv(tsv_file_path):
    """Prečíta TSV súbor a skontroluje, či každý riadok obsahuje presne 21 stĺpcov."""

    if not os.path.exists(tsv_file_path):
        print(f"Chyba: Súbor nenájdený na ceste: {tsv_file_path}")
        return

    print(f"--- Diagnostika TSV Súboru ---")
    print(f"Očakávaný počet stĺpcov: {EXPECTED_COLUMNS}")
    print(f"Čítanie súboru: {tsv_file_path}\n")

    inconsistent_rows = 0
    row_number = 0

    try:
        with open(tsv_file_path, 'r', encoding='utf-8') as tsvfile:
            reader = csv.reader(tsvfile, delimiter='\t')
            
            # Preskočíme hlavičku
            try:
                header = next(reader)
                row_number += 1
            except StopIteration:
                print("Súbor je prázdny.")
                return

            for row_list in reader:
                row_number += 1
                actual_columns = len(row_list)
                
                if actual_columns != EXPECTED_COLUMNS:
                    inconsistent_rows += 1
                    
                    # Logovanie chybných riadkov
                    print(f" Riadok {row_number} (Chyba): Očakávaných {EXPECTED_COLUMNS} stĺpcov, nájdených {actual_columns}.")
                    
                    # Pre riadok 14984 a iné kritické
                    if row_number == 14984:
                        print(f"  --> Obsah posledného stĺpca: {repr(row_list[-1])}")
                        print(f"  --> Reprezentácia riadku (len zopár znakov): {repr(row_list[:5])}")
                    
                    if inconsistent_rows > 50:
                        print("... Príliš veľa chybových riadkov. Diagnostika zastavená.")
                        break

    except Exception as e:
        print(f"Kritická chyba pri čítaní súboru: {e}")
    finally:
        print(f"\n--- Zhrnutie ---")
        print(f"Celkový počet spracovaných riadkov (vrátane hlavičky): {row_number}")
        print(f"Počet riadkov s chybným počtom stĺpcov: {inconsistent_rows}")


if __name__ == '__main__':
    # --- HARDCODED CESTA K SÚBORU ---
    TSV_FILE_PATH = "/workspaces/vinf/zadanie1/scripts/lucene/final_merged_data_fixed2.tsv"
    
    diagnose_tsv(TSV_FILE_PATH)