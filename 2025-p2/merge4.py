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
        
        # Určenie kľúčov pre konkrétny dataset
        is_tsf1 = (path == tsf1_path)
        title_key = TSF1_TITLE_KEY if is_tsf1 else TSF2_TITLE_KEY
        author_key = TSF1_AUTHOR_KEY if is_tsf1 else TSF2_AUTHOR_KEY

        # Aplikácia čistenia textu na stĺpce pre zlučovanie
        for key in [title_key, author_key]:
            if key in df.columns:
                df[f'{key}_clean'] = df[key].apply(clean_text)
            else:
                print(f"CHYBA: V súbore {path} chýba stĺpec {key}!")
                return pd.DataFrame()
            
        # Pridanie unikátneho indexu (dôležité pre zlučovanie)
        df['unique_index'] = df.index
        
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
# FUZZY IDENTIFIKÁCIA ZHODY PRE ZLUČOVANIE (NOVÁ FUNKCIA)
# ====================================================================

def find_match_indices(tsf1: pd.DataFrame, tsf2: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """
    Identifikuje zhodné riadky na základe váženého skóre a vracia DataFrame s indexmi a skóre.
    """
    if tsf1.empty or tsf2.empty:
        return pd.DataFrame()
        
    matches: List[Dict[str, Any]] = []

    # Zoznamy vyčistených hodnôt TSF2 pre rýchlejší rapidfuzz (použijeme ako 'choices')
    # Tuple obsahuje (vyčistená hodnota, index v TSV2)
    tsf2_titles_choices = tsf2[f'{TSF2_TITLE_KEY}_clean'].tolist()
    tsf2_author_clean_values = tsf2[f'{TSF2_AUTHOR_KEY}_clean'].tolist() # Potrebné pre skóre Autora

    for idx1, row1 in tsf1.iterrows():
        title1_clean = row1[f'{TSF1_TITLE_KEY}_clean']
        author1_clean = row1[f'{TSF1_AUTHOR_KEY}_clean']

        if not title1_clean and not author1_clean:
            continue

        # 1. Nájdenie najlepšej zhody pre Názov v TSF2
        # title_match: (zhodný reťazec, skóre, index v choices)
        title_match: Tuple[str, float, int] = process.extractOne(
            title1_clean, tsf2_titles_choices, scorer=fuzz.token_set_ratio, score_cutoff=70
        ) if title1_clean else None
        
        if not title_match:
            continue

        # Získanie indexu riadku TSF2 z pôvodného DataFrame
        # index v title_match[2] je len index v liste 'tsf2_titles_choices'
        tsf2_list_index = title_match[2] 
        
        # Skutočný index (z stĺpca 'unique_index')
        tsf2_unique_index = tsf2.iloc[tsf2_list_index]['unique_index']
        
        # Vyčistená hodnota Autora z nájdeného riadku TSF2
        author2_clean = tsf2_author_clean_values[tsf2_list_index]

        # 2. Vypočítame presné skóre Autora
        author_score = fuzz.token_set_ratio(author1_clean, author2_clean)

        # 3. Vypočítame KOMBINÉ VÁŽENÉ SKÓRE
        combined_score = (WEIGHT_TITLE * title_match[1]) + (WEIGHT_AUTHOR * author_score)
        
        if combined_score >= threshold:
            matches.append({
                "tsf1_index": row1['unique_index'], 
                "tsf2_index": tsf2_unique_index,
                "combined_score": round(combined_score, 2)
            })

    return pd.DataFrame(matches)

# ====================================================================
# HLAVNÝ PROCES
# ====================================================================
if not tsf1.empty and not tsf2.empty:
    print(f"\n🚀 Spúšťam fuzzy identifikáciu zhôd s prahom: {COMBINED_THRESHOLD}")
    
    # Krok 1: Identifikácia zhôd a získanie DataFrame s indexami zhôd
    match_indices_df = find_match_indices(tsf1.copy(), tsf2.copy(), COMBINED_THRESHOLD)
    
    # Odstránenie dočasných čistiacich stĺpcov z TSF1 pred zlučovaním
    tsf1_clean = tsf1.drop(columns=[f'{TSF1_TITLE_KEY}_clean', f'{TSF1_AUTHOR_KEY}_clean', 'unique_index'], errors='ignore')
    
    # Príprava TSF2 pre zlučovanie: Premenovanie stĺpcov TSF2
    tsf2_cols_to_rename = {
        TSF2_TITLE_KEY: 'title_tsf2', 
        TSF2_AUTHOR_KEY: 'author_tsf2',
        'style': 'style_tsf2',
        'media': 'media_tsf2',
    }
    # Všetky ostatné stĺpce z TSF2, ktoré nie sú kľúče, sa pridajú s príponou _tsf2
    tsf2_renamed = tsf2.drop(columns=[f'{TSF2_TITLE_KEY}_clean', f'{TSF2_AUTHOR_KEY}_clean'], errors='ignore').rename(columns=tsf2_cols_to_rename)
    
    # ----------------------------------------------------------------
    # Krok 2: VLASTNÉ ZLUČOVANIE (LEFT JOIN na základe zhôd)
    # ----------------------------------------------------------------
    
    # Zlúčime TSF1 so zistenými indexami zhôd
    tsf1_with_matches = pd.merge(
        tsf1_clean,
        match_indices_df,
        left_on=tsf1_clean.index,  # Spojenie na základe indexu
        right_on='tsf1_index',
        how='left'
    ).drop(columns=['key_0', 'tsf1_index'], errors='ignore')
    
    # Zlúčime výsledok s TSF2, čím pripojíme všetky dáta z TSF2, pre ktoré bola nájdená zhoda
    final_merged_df = pd.merge(
        tsf1_with_matches,
        tsf2_renamed,
        left_on='tsf2_index',
        right_on='unique_index',
        how='left' # LEFT JOIN zaistí, že všetky riadky TSF1 sa zachovajú
    ).drop(columns=['unique_index_x', 'unique_index_y', 'tsf2_index'], errors='ignore')

    # ----------------------------------------------------------------
    # Krok 3: COALESCE (Uprednostnenie TSF1 pre spoločné stĺpce)
    # ----------------------------------------------------------------
    
    # Zlúčené stĺpce TSF2 sú teraz pripojené (napr. Style je v 'style' a 'style_tsf2')
    
    # Spoločné stĺpce, ktoré chceme zlúčiť, uprednostňujúc TSF1
    COALESCE_COLS = {
        TSF1_TITLE_KEY: 'title_tsf2',
        TSF1_AUTHOR_KEY: 'author_tsf2',
        'style': 'style_tsf2',
        'media': 'media_tsf2',
    }

    for col_tsf1, col_tsf2_renamed in COALESCE_COLS.items():
        if col_tsf1 in final_merged_df.columns and col_tsf2_renamed in final_merged_df.columns:
            # Ak TSF1 má hodnotu (je neprázdny), ponechaj TSF1. Inak použi TSF2.
            # Upravíme stĺpec TSF1 (napr. 'name') tak, aby prevzal hodnotu z 'title_tsf2', ak je 'name' prázdne.
            final_merged_df[col_tsf1] = final_merged_df.apply(
                lambda row: row[col_tsf1] if row[col_tsf1] else row[col_tsf2_renamed], axis=1
            )
            # Odstránime stĺpec z TSF2, ktorý sme už zlúčili
            final_merged_df = final_merged_df.drop(columns=[col_tsf2_renamed])

    
    # ----------------------------------------------------------------
    # Krok 4: Uloženie finálneho datasetu
    # ----------------------------------------------------------------
    
    print(f"Nájdených a zlúčených zhôd: {len(match_indices_df)}")
    
    output_match_path = os.path.join(output_dir, "final_fuzzy_merged_data_v3.tsv")
    final_merged_df.to_csv(output_match_path, sep="\t", index=False, encoding='utf-8')
    print(f"\n✅ Úspešne zlúčených {len(final_merged_df)} záznamov do súboru: {output_match_path}")
    print("\nPrvých 5 záznamov výsledného datasetu (Name/Author sú primárne z TSF1):")
    print(final_merged_df.head())
    
else:
    print("\nZlučovanie nebolo spustené, pretože jeden alebo oba datasety neboli správne načítané.")