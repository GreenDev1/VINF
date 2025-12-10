import pandas as pd
import json
import os # <-- PRIDANÝ IMPORT
from rapidfuzz import fuzz, process
from typing import Dict, Any, List, Tuple

# ====================================================================
# NASTAVENIE CIET
# ====================================================================

# Cesta k vášmu TSV súboru (s novým formátom).
# POZOR: Pre správnu funkčnosť je potrebné, aby bol súbor skutočne TSV
# (oddelenie tabulátorom) a mal v prvom riadku hlavičku s názvami stĺpcov
# ID, Filename, Name, Author, Date, Style, Series, Genre, Media, Tags, ExternalURL.
# Ak sa stĺpce v novom súbore zmenili, kód to automaticky spracuje.
# tsf_path = "C:/Users/lubom/Desktop/stu/7sem/vinf/zadanie1/scripts/extracted_data.tsv"

# --- CONFIGURATION ---
output_dir = r'D:\vinf\extracted_data'
# Input file (the one with the corrupted Filename)
tsf_path = os.path.join(output_dir, 'extracted_data_wurl.tsv')
# Cesta k adresáru s JSON súbormi.
json_dir = "C:/Users/lubom/Desktop/stu/7sem/vinf/output2/cleaned_json_pages"

# KĽÚČE PRE ZLUČOVANIE
tsf_title_key = "name" # Kľúč pre názov diela v TSV súbore (stĺpec 'Name')
json_title_key = "title" # Kľúč pre názov diela v JSON súboroch (pole 'title')

# ====================================================================
# FUNKCIE PRE SPRACOVANIE DÁT
# ====================================================================

def load_data(tsf_path: str, json_dir: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Načíta TSV a JSON dáta a normalizuje názvy stĺpcov."""
    print(f"Načítavam TSV súbor z: {tsf_path}")
    try:
        # Načítanie TSV/SF dát
        tsf_data = pd.read_csv(tsf_path, sep="\t")
        print(f"Úspešne načítané TSV dáta. Počet riadkov: {len(tsf_data)}")
    except Exception as e:
        print(f"CHYBA pri načítaní TSV/SF súboru: {e}")
        return pd.DataFrame(), pd.DataFrame()


    print(f"Načítavam JSON súbory z adresára: {json_dir}")
    json_data: List[Dict[str, Any]] = []

    # Čítanie všetkých JSON súborov v špecifikovanom adresári
    for filename in os.listdir(json_dir):
        if filename.endswith(".json"):
            file_path = os.path.join(json_dir, filename)
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    json_data.append(data)
            except Exception as e:
                print(f"CHYBA pri načítaní alebo parsovaní súboru {filename}: {e}")

    json_df = pd.DataFrame(json_data)
    print(f"Úspešne načítané JSON dáta. Počet riadkov: {len(json_df)}")

    # Normalizácia názvov stĺpcov pre konzistenciu (očistenie a malými písmenami)
    tsf_data.columns = tsf_data.columns.str.strip().str.lower()
    json_df.columns = json_df.columns.str.strip().str.lower()
    
    # Kontrola existencie kľúčov pre zlučovanie
    if tsf_title_key not in tsf_data.columns:
        print(f"CHYBA: Kľúč pre TSV zlučovanie '{tsf_title_key}' nebol nájdený v stĺpcoch TSV súboru: {list(tsf_data.columns)}")
    if json_title_key not in json_df.columns:
        print(f"CHYBA: Kľúč pre JSON zlučovanie '{json_title_key}' nebol nájdený v stĺpcoch JSON dát: {list(json_df.columns)}")

    return tsf_data, json_df


def fuzzy_merge(tsf_df: pd.DataFrame, json_df: pd.DataFrame, key1: str, key2: str, threshold: int = 90) -> Tuple[pd.DataFrame, List[str]]:
    """
    Vykoná Fuzzy Merge (približné zlučovanie) medzi dvoma DataFrame na základe kľúčov.
    
    key1: Názov stĺpca pre zlučovanie v tsf_df (napr. 'name').
    key2: Názov stĺpca pre zlučovanie v json_df (napr. 'title').
    """
    merged_rows: List[Dict[str, Any]] = []
    matched_titles: List[str] = []

    # Pripravíme si zoznam názvov z JSON na vyhľadávanie
    json_titles = json_df[key2].dropna().astype(str).tolist()

    if not json_titles:
        print("UPOZORNENIE: JSON dáta neobsahujú žiadne názvy na zlučovanie. Zlučovanie nemôže prebehnúť.")
        return pd.DataFrame(), []

    for _, row in tsf_df.iterrows():
        tsf_title = str(row.get(key1, '')).strip() # Ošetríme, ak stĺpec chýba alebo je NaN

        if not tsf_title:
            continue

        # Nájdenie najlepšej zhody
        # Používame .get() s defaultnou hodnotou pre ošetrenie chýbajúcich stĺpcov po zmenách formátu
        match = process.extractOne(tsf_title, json_titles, scorer=fuzz.ratio, score_cutoff=threshold)

        if match:
            # match[0] je JSON názov, match[1] je skóre
            json_match_row = json_df[json_df[key2] == match[0]].iloc[0]
            matched_titles.append(tsf_title)

            # --- Zlučovanie a konsolidácia polí pre nový výstup ---
            # Tu je potrebné použiť nové názvy stĺpcov z TSF (sú už normalizované na malé písmená)
            
            # Pomocná funkcia na získanie hodnoty a ošetrenie NaN/chýbajúcej hodnoty
            def get_tsf_value(col_name, default=None):
                return str(row.get(col_name)) if pd.notna(row.get(col_name)) and row.get(col_name) is not None else default

            # Kombinácia polí
            merged_row = {
                "Title": json_match_row[key2],  # Prefer JSON title
                "Author": get_tsf_value("author"),  # TSF author (nový názov stĺpca "author")
                
                # Uistíme sa, že dáta z JSON existujú, inak použijeme dáta z TSF (nový stĺpec 'date')
                "Year": json_match_row.get("year", get_tsf_value("date")),
                
                "Tags/Categories": "; ".join(
                    filter(None, [
                        get_tsf_value("tags"),
                        "; ".join(json_match_row.get("categories", []))
                    ])
                ),
                "Style/Type": "; ".join(
                    filter(None, [
                        get_tsf_value("style"),
                        json_match_row.get("type")
                    ])
                ),
                "Media": "; ".join(
                    filter(None, [
                        get_tsf_value("media"),
                        json_match_row.get("medium")
                    ])
                ),
                "Museum": json_match_row.get("museum"),
                "City": json_match_row.get("city"),
                "Text": json_match_row.get("text"),
                # Pridávame aj ID a Filename z nového TSV súboru, ak existujú
                "ID_TSF": get_tsf_value("id"),
                "Filename_TSF": get_tsf_value("filename"),
            }
            merged_rows.append(merged_row)

    # Vytvorenie DataFrame so zlučenými výsledkami
    merged_df = pd.DataFrame(merged_rows)
    return merged_df, matched_titles

# ====================================================================
# HLAVNÝ PROCES
# ====================================================================

tsf_data, json_df = load_data(tsf_path, json_dir)

if not tsf_data.empty and not json_df.empty:
    # Vykonanie zlučovania
    print("\nSpúšťam fuzzy zlučovanie...")
    merged_data, matched_titles = fuzzy_merge(tsf_data, json_df, tsf_title_key, json_title_key, threshold=90)

    # Uloženie zlučeného datasetu
    output_path = "merged_dataset22.csv"
    merged_data.to_csv(output_path, index=False, encoding='utf-8')
    print(f"\nÚspešne uložené zlučené dáta do: {output_path}")

    # Log zhodných titulov a počet
    print(f"Počet nájdených záznamov (zhôd): {len(matched_titles)}")
    # print("Nájdené tituly:", matched_titles[:10]) # Vypíšeme len prvých 10 pre prehľad
else:
    print("\nProces zlučovania nebol spustený kvôli chybe pri načítaní dát.")