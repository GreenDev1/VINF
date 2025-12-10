import pandas as pd
from rapidfuzz import process, fuzz
from typing import List, Dict, Any, Tuple
import os

# ====================================================================
# NASTAVENIE CIET A KĽÚČOV
# ====================================================================

# Paths to input files
output_dir = r'D:\vinf\extracted_data'
# Input file (the one with the corrupted Filename)
tsf1_path = os.path.join(output_dir, 'normalized_data.tsv')
# tsf1_path = "normalized_data.tsv"  # Prvý dataset (váš nový formát)
tsf2_path = r"C:\Users\lubom\Desktop\stu\7sem\vinf\zadanie1\scripts\cleaned_json_data.tsv"
# Kľúče pre zlučovanie po normalizácii na malé písmená
TSF1_TITLE_KEY = "name"
TSF1_AUTHOR_KEY = "author"

TSF2_TITLE_KEY = "title" # Pôvodne 'Title' v cleaned_json_data.tsv
TSF2_AUTHOR_KEY = "author" # Pôvodne 'Author' v cleaned_json_data.tsv

MATCHING_THRESHOLD = 90

# ====================================================================
# NAČÍTANIE A PRÍPRAVA DÁT
# ====================================================================

def load_and_prepare_data(path: str) -> pd.DataFrame:
    """Načíta TSV súbor, normalizuje názvy stĺpcov a ošetrí dáta."""
    try:
        df = pd.read_csv(path, sep="\t")
        
        # Normalizácia názvov stĺpcov pre konzistenciu (očistenie a malými písmenami)
        df.columns = df.columns.str.strip().str.lower()
        
        # Nahradenie potenciálnych NaN/None hodnôt prázdnymi reťazcami v textových stĺpcoch
        df = df.fillna("")
        
        print(f"Úspešne načítaný súbor: {path} s {len(df)} záznamami.")
        return df
    except FileNotFoundError:
        print(f"CHYBA: Súbor nebol nájdený: {path}")
        return pd.DataFrame()
    except Exception as e:
        print(f"CHYBA pri načítaní {path}: {e}")
        return pd.DataFrame()

tsf1 = load_and_prepare_data(tsf1_path)
tsf2 = load_and_prepare_data(tsf2_path)

# 2. Kontrola stĺpcov pred spustením zlučovania
required_cols_tsf1 = [TSF1_TITLE_KEY, TSF1_AUTHOR_KEY]
required_cols_tsf2 = [TSF2_TITLE_KEY, TSF2_AUTHOR_KEY]

if not all(col in tsf1.columns for col in required_cols_tsf1) or tsf1.empty:
    print(f"CHYBA: TSF1 (normalized_data.tsv) neobsahuje všetky kľúčové stĺpce: {required_cols_tsf1}. Alebo je prázdny.")
    tsf1 = pd.DataFrame()

if not all(col in tsf2.columns for col in required_cols_tsf2) or tsf2.empty:
    print(f"CHYBA: TSF2 (cleaned_json_data.tsv) neobsahuje všetky kľúčové stĺpce: {required_cols_tsf2}. Alebo je prázdny.")
    tsf2 = pd.DataFrame()

# ====================================================================
# FUZZY ZLUČOVACIA FUNKCIA
# ====================================================================

def match_titles_and_authors(tsf1: pd.DataFrame, tsf2: pd.DataFrame, title_key1: str, author_key1: str, title_key2: str, author_key2: str, threshold: int) -> List[Dict[str, Any]]:
    """
    Vykoná približné zlučovanie (fuzzy match) na základe názvu a autora 
    medzi dvoma DataFrame a vráti zoznam nájdených zhôd.
    """
    if tsf1.empty or tsf2.empty:
        return []
        
    matches: List[Dict[str, Any]] = []

    # Zoznam hodnôt pre rýchlejšie vyhľadávanie v druhom datasete
    tsf2_titles = tsf2[title_key2].astype(str).tolist()
    tsf2_authors = tsf2[author_key2].astype(str).tolist()

    for _, row1 in tsf1.iterrows():
        # Bezpečné získanie a čistenie hodnôt z TSF1
        title1 = str(row1.get(title_key1, "")).strip()
        author1 = str(row1.get(author_key1, "")).strip()

        if not title1 and not author1:
            continue

        # 1. Nájdenie najbližšej zhody pre Názov
        title_match: Tuple[str, float] = process.extractOne(
            title1, tsf2_titles, scorer=fuzz.ratio, score_cutoff=threshold
        ) if title1 else None
        
        # 2. Nájdenie najbližšej zhody pre Autora
        author_match: Tuple[str, float] = process.extractOne(
            author1, tsf2_authors, scorer=fuzz.ratio, score_cutoff=threshold
        ) if author1 else None
        
        # POZOR: Pôvodný kód vyžadoval zhodu v OBOCH poliach naraz. 
        # Ak chcete, aby sa zhodovali len tituly ALEBO autori, zmeňte 'and' na 'or'.
        if title_match and author_match:
            matches.append({
                "Title (TSF1)": title1,
                "Author (TSF1)": author1,
                "Matched Title (TSF2)": title_match[0],
                "Matched Author (TSF2)": author_match[0],
                "Title Similarity Score": round(title_match[1], 2),
                "Author Similarity Score": round(author_match[1], 2),
            })

    return matches

# ====================================================================
# HLAVNÝ PROCES
# ====================================================================

if not tsf1.empty and not tsf2.empty:
    # Vykonanie zlučovania
    print("\nSpúšťam fuzzy zlučovanie na základe názvu a autora...")
    
    matches = match_titles_and_authors(
        tsf1, 
        tsf2, 
        TSF1_TITLE_KEY, 
        TSF1_AUTHOR_KEY, 
        TSF2_TITLE_KEY, 
        TSF2_AUTHOR_KEY, 
        MATCHING_THRESHOLD
    )

    # Konverzia zhôd na DataFrame a tlač
    matches_df = pd.DataFrame(matches)

    print(f"\nNájdene zhody (spolu {len(matches_df)}):")
    print(matches_df.head())

    # Uloženie do súboru
    output_match_path = "matched_titles_and_authors2.tsv"
    matches_df.to_csv(output_match_path, sep="\t", index=False, encoding='utf-8')
    print(f"\nÚspešne uložené zhody do súboru: {output_match_path}")

else:
    print("\nZlučovanie nebolo spustené, pretože jeden alebo oba datasety neboli správne načítané.")