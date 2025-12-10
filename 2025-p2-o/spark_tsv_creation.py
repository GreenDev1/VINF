import os

def merge_spark_output_to_tsv(input_dir, output_file):
    # 1. Definícia hlavičky (musí sedieť s poradím v Spark skripte)
    # Poradie: nazov, artist, year, type, medium, caption, height_m, width_m, city, categories, default_sort, zaciatocne_info
    headers = [
        "nazov", 
        "artist", 
        "year", 
        "type", 
        "medium", 
        "caption", 
        "height_m", 
        "width_m", 
        "city", 
        "categories", 
        "default_sort", 
        "zaciatocne_info"
    ]

    print(f"Hľadám súbory v priečinku: {input_dir}")
    
    # Skontrolujeme, či priečinok existuje
    if not os.path.exists(input_dir):
        print(f"Chyba: Vstupný priečinok '{input_dir}' neexistuje.")
        return

    # Získame zoznam všetkých 'part-' súborov (Spark generuje názvy ako part-00000...)
    # Ignorujeme súbory ako _SUCCESS alebo .crc
    files_to_merge = [f for f in os.listdir(input_dir) if f.startswith("part-") and not f.endswith(".crc")]
    
    # Zoradíme ich, aby bolo poradie deterministické (voliteľné)
    files_to_merge.sort()

    if not files_to_merge:
        print("V priečinku sa nenašli žiadne dátové súbory (začínajúce na 'part-').")
        return

    print(f"Nájdených {len(files_to_merge)} čiastkových súborov. Začínam spájanie...")

    # 2. Vytvorenie a zápis do finálneho súboru
    try:
        with open(output_file, 'w', encoding='utf-8') as f_out:
            # A. Zapíšeme hlavičku oddelenú tabulátormi
            f_out.write('\t'.join(headers) + '\n')

            # B. Prechádzame jednotlivé súbory a lepíme ich obsah
            line_count = 0
            for filename in files_to_merge:
                file_path = os.path.join(input_dir, filename)
                
                with open(file_path, 'r', encoding='utf-8') as f_in:
                    # Čítame po riadkoch pre šetrenie pamäte (ak sú súbory obrovské)
                    for line in f_in:
                        f_out.write(line)
                        line_count += 1
            
            print(f"Hotovo! Spojený súbor bol vytvorený: {output_file}")
            print(f"Celkový počet riadkov (bez hlavičky): {line_count}")

    except Exception as e:
        print(f"Nastala chyba pri spájaní súborov: {e}")

# --- Konfigurácia ciest ---
if __name__ == "__main__":
    # Cesta k priečinku, kam Spark uložil dáta (z predchádzajúceho skriptu)
    # Upravte podľa vašej reálnej cesty
    INPUT_SPARK_DIR = "D:/vinf/wiki/wiki_extracted_data_tsv_v2"
    
    # Cesta pre výsledný spojený súbor
    OUTPUT_MERGED_FILE = "D:/vinf/wiki/final_wiki_data.tsv"

    merge_spark_output_to_tsv(INPUT_SPARK_DIR, OUTPUT_MERGED_FILE)