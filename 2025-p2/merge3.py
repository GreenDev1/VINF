import pandas as pd
import re
from rapidfuzz import process, fuzz
from typing import List, Dict, Any, Tuple
import os

# ====================================================================
# NASTAVENIE CIET A KĽÚČOV
# !!! CESTY SÚ OPRAVENÉ POMOCOU R-STRING PRED REŤAZCOM !!!
# ====================================================================

output_dir = r'D:\vinf\extracted_data'

# Paths to input files
tsf1_path = os.path.join(output_dir, 'normalized_data.tsv')
# tsf1_path = "normalized_data.tsv"  # Prvý dataset (váš nový formát)
tsf2_path = r"C:\Users\lubom\Desktop\stu\7sem\vinf\zadanie1\scripts\cleaned_json_data.tsv"

#tsf1_path = r"C:\Users\lubom\Desktop\stu\7sem\vinf\zadanie1\scripts\normalized_data.tsv"
tsf2_path = r"C:\Users\lubom\Desktop\stu\7sem\vinf\zadanie1\scripts\cleaned_json_data.tsv"

# Kľúče pre zlučovanie po normalizácii na malé písmená
TSF1_TITLE_KEY = "name"
TSF1_AUTHOR_KEY = "author"

TSF2_TITLE_KEY = "title"
TSF2_AUTHOR_KEY = "author"

# Prah pre KOMBINOVANÉ skóre (menej prísne ako predtým)
# Napr. 85.0 je dobrý kompromis.
COMBINED_THRESHOLD = 85.0 

# Váhy: Upravte, čo je dôležitejšie. 
# Predpoklad: Názov (Title) je dôležitejší ako Autor (Author).
WEIGHT_TITLE = 0.7 
WEIGHT_AUTHOR = 0.3 

# ====================================================================
# PREDSPRACUJÚCA FUNKCIA: ZLEPŠENIE ZHODY
# ====================================================================

def clean_text(text: str) -> str:
    """Odstráni interpunkciu, zbytočné medzery a konvertuje na malé písmená."""
    if not text:
        return ""
    # Odstránenie bežnej interpunkcie
    text = re.sub(r'[^\w\s]', '', text) 
    # Odstránenie čísel (často ide o rok v názve, napr. "Mona Lisa (1503)")
    text = re.sub(r'\d+', '', text)
    # Odstránenie extra bielych miest a prevedenie na malé písmená
    return " ".join(text.split()).lower()

# ====================================================================
# NAČÍTANIE A PRÍPRAVA DÁT
# ====================================================================

def load_and_prepare_data(path: str) -> pd.DataFrame:
    """Načíta TSV súbor, normalizuje názvy stĺpcov, ošetrí dáta a vyčistí kľúčové stĺpce."""
    try:
        df = pd.read_csv(path, sep="\t")
        df.columns = df.columns.str.strip().str.lower()
        df = df.fillna("")
        
        # Aplikácia čistenia textu na stĺpce pre zlučovanie
        for key in [TSF1_TITLE_KEY, TSF1_AUTHOR_KEY] if path == tsf1_path else [TSF2_TITLE_KEY, TSF2_AUTHOR_KEY]:
            if key in df.columns:
                # Vytvoríme nový, vyčistený stĺpec pre fuzzy matching
                df[f'{key}_clean'] = df[key].apply(clean_text)
            else:
                print(f"CHYBA: V súbore {path} chýba stĺpec {key}!")
                return pd.DataFrame()
        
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


# ====================================================================
# FUZZY ZLUČOVACIA FUNKCIA S VÁŽENÝM SKÓRE
# ====================================================================

def match_titles_and_authors(tsf1: pd.DataFrame, tsf2: pd.DataFrame, threshold: float) -> List[Dict[str, Any]]:
    """
    Vykoná zlučovanie na základe váženého skóre (Title a Author).
    Používa Token Set Ratio pre lepšiu toleranciu poradia slov.
    """
    if tsf1.empty or tsf2.empty:
        return []
        
    matches: List[Dict[str, Any]] = []

    # Zoznamy vyčistených hodnôt pre rýchlejšie vyhľadávanie v TSF2
    tsf2_titles_clean = tsf2[f'{TSF2_TITLE_KEY}_clean'].tolist()
    tsf2_authors_clean = tsf2[f'{TSF2_AUTHOR_KEY}_clean'].tolist()

    for idx, row1 in tsf1.iterrows():
        # Používame vyčistené hodnoty z TSF1
        title1_clean = row1[f'{TSF1_TITLE_KEY}_clean']
        author1_clean = row1[f'{TSF1_AUTHOR_KEY}_clean']

        if not title1_clean and not author1_clean:
            continue

        # 1. Nájdenie najlepšej zhody pre Názov
        title_match: Tuple[str, float] = process.extractOne(
            title1_clean, tsf2_titles_clean, scorer=fuzz.token_set_ratio, score_cutoff=70 # nižší cutoff pre rýchlejšiu pred-selekciu
        ) if title1_clean else None
        
        # Ak sa nenašla ani hrubá zhoda názvu, preskočíme
        if not title_match:
            continue

        # Získame index riadku TSF2, ktorý sa najlepšie zhoduje
        # (na základe vyčisteného stĺpca, ale potrebujeme skutočný riadok)
        tsf2_match_row = tsf2[tsf2[f'{TSF2_TITLE_KEY}_clean'] == title_match[0]].iloc[0]
        
        # Získame skutočné, nečistené hodnoty pre záznam
        title2_original = tsf2_match_row[TSF2_TITLE_KEY]
        author2_clean = tsf2_match_row[f'{TSF2_AUTHOR_KEY}_clean']

        # 2. Vypočítame presné skóre Autora medzi TSF1 a nájdeným riadkom TSF2
        # Používame fuzz.token_set_ratio, čo je kľúčové pre ignorovanie poradia
        author_score = fuzz.token_set_ratio(author1_clean, author2_clean)

        # 3. Vypočítame KOMBINÉ VÁŽENÉ SKÓRE
        combined_score = (WEIGHT_TITLE * title_match[1]) + (WEIGHT_AUTHOR * author_score)
        
        if combined_score >= threshold:
            # Ak skóre prešlo prahom, zaznamenáme zhodu
            matches.append({
                "Title (TSF1)": row1[TSF1_TITLE_KEY], # pôvodné nečistené dáta
                "Author (TSF1)": row1[TSF1_AUTHOR_KEY], # pôvodné nečistené dáta
                "Matched Title (TSF2)": title2_original, 
                "Matched Author (TSF2)": tsf2_match_row[TSF2_AUTHOR_KEY],
                "Title Similarity Score (Token Set)": round(title_match[1], 2),
                "Author Similarity Score (Token Set)": round(author_score, 2),
                "Combined Weighted Score": round(combined_score, 2)
            })

    return matches

# ====================================================================
# HLAVNÝ PROCES
# ====================================================================

if not tsf1.empty and not tsf2.empty:
    print(f"\nSpúšťam fuzzy zlučovanie s váženým prahom: {COMBINED_THRESHOLD}")
    
    matches = match_titles_and_authors(tsf1, tsf2, COMBINED_THRESHOLD)

    # Konverzia zhôd na DataFrame a tlač
    matches_df = pd.DataFrame(matches)

    print(f"\nNájdene zhody (spolu {len(matches_df)}):")
    
    # Pridáme kontrolu, či nebol DataFrame prázdny, aby sme predišli chybe
    if not matches_df.empty:
        print(matches_df.head())

        # Uloženie do súboru
        output_match_path = "matched_titles_and_authors_v2.tsv"
        matches_df.to_csv(output_match_path, sep="\t", index=False, encoding='utf-8')
        print(f"\nÚspešne uložené zhody do súboru: {output_match_path}")
    else:
        print("Neboli nájdené žiadne zhody nad definovaným prahom.")

else:
    print("\nZlučovanie nebolo spustené, pretože jeden alebo oba datasety neboli správne načítané.")