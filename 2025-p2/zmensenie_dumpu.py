import bz2
import os

# --- NASTAVENIA ---
# UPRAVTE CESTU k vasmu .bz2 suboru
INPUT_PATH = "D:/vinf/wiki/enwiki-latest-pages-articles.xml.bz2" 
OUTPUT_PATH = "D:/vinf/wiki/wiki_head_sample.xml"
# Koľko dekomprimovaných bajtov chceme prečítať (5 MB)
NUM_BYTES_TO_READ = 5 * 1024 * 1024 
# --------------------

def create_raw_head_sample(input_path, output_path, num_bytes):
    """
    Dekomprimuje a zapíše prvých N bajtov zo súboru .bz2 do nového súboru.
    Ignoruje XML štruktúru, zameriava sa len na raw dáta.
    """
    if not os.path.exists(input_path):
        print(f"❌ Chyba: Vstupný súbor nebol nájdený: {input_path}")
        return

    print(f"🚀 Začínam dekompresiu a zápis prvých {num_bytes / 1024 / 1024:.2f} MB surových dát...")
    
    try:
        # Otvorenie .bz2 súboru pre čítanie
        with bz2.BZ2File(input_path, 'rb') as source_file:
            
            # Dekomprimuje a prečíta prvých N bajtov
            raw_data = source_file.read(num_bytes)
            
            # Zápis prečítaných (už dekomprimovaných) dát do výstupného súboru
            with open(output_path, 'wb') as outfile:
                outfile.write(raw_data)
        
        # Súbor, ktorý sme vytvorili, nebude validné XML (bude useknutý), 
        # ale obsahuje nepoškodenú hlavičku a dáta
        
        print(f"\n✅ Vytvorenie RAW vzorky DOKONČENÉ.")
        print(f"Súbor {output_path} obsahuje prvých {len(raw_data) / 1024:.2f} kB dekomprimovaných dát.")

    except Exception as e:
        print(f"❌ Chyba pri dekompresii alebo zápise: {e}")

if __name__ == "__main__":
    # Nastavte cestu k vášmu .bz2 súboru
    create_raw_head_sample(INPUT_PATH, OUTPUT_PATH, NUM_BYTES_TO_READ)