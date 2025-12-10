import bz2
import os

# --- NASTAVENIA ---
INPUT_PATH = "D:/vinf/wiki/enwiki-latest-pages-articles.xml.bz2" 
OUTPUT_PATH = "D:/vinf/wiki/wiki_quick_spark_sample.xml"
# Koľko dekomprimovaných MB chceme prečítať
NUM_MB_TO_READ = 1000 
# --------------------

def create_raw_spark_sample(input_path, output_path, num_mb):
    """
    Dekomprimuje prvých N MB surových dát, nájde posledný kompletný <page> tag
    a ručne uzavrie XML štruktúru.
    """
    num_bytes = num_mb * 1024 * 1024
    
    if not os.path.exists(input_path):
        print(f"Chyba: Vstupný súbor nebol nájdený: {input_path}")
        return

    print(f"Začínam dekompresiu a čítanie prvých {num_mb} MB surových dát...")
    
    try:
        # 1. Čítanie a dekompresia
        with bz2.BZ2File(input_path, 'rb') as source_file:
            raw_data = source_file.read(num_bytes)
            
        # 2. Konverzia na reťazec (na vyhľadávanie tagov)
        xml_content = raw_data.decode('utf-8', errors='ignore')

        # 3. Nájdenie miesta pre ručné ukončenie tagov
        
        # Aby sme získali aspoň nejaký článok, nájdeme koniec prvého alebo druhého <page> tagu.
        # Použijeme posledný výskyt tagu </page> v prečítanom bloku.
        
        # Názov tagu <page> v XML
        PAGE_END_TAG = "</page>"
        
        last_page_end = xml_content.rfind(PAGE_END_TAG)
        
        if last_page_end == -1:
            print("Chyba: Nepodarilo sa nájsť ani jeden tag </page> v prvých 10 MB.")
            # V takom prípade uložíme aspoň hlavičku
            final_content = xml_content + "\n</mediawiki>"
        else:
            # Režeme obsah tesne za nájdený </page> tag
            cutoff_index = last_page_end + len(PAGE_END_TAG)
            
            # Pripojíme ukončovací tag </mediawiki> (xmlns je vo vnútri hlavičky)
            final_content = xml_content[:cutoff_index] + "\n</mediawiki>"

        # 4. Zápis finálneho (opraveného) XML súboru
        with open(output_path, 'w', encoding='utf-8') as outfile:
            outfile.write(final_content)
        
        print(f"\nVytvorenie SPARK VZORKY DOKONČENÉ.")
        print(f"Súbor {output_path} bol vytvorený. Obsahuje kompletnú hlavičku a aspoň 1 validný <page> element.")

    except Exception as e:
        print(f"Vážna chyba pri spracovaní: {e}")

if __name__ == "__main__":
    create_raw_spark_sample(INPUT_PATH, OUTPUT_PATH, NUM_MB_TO_READ)