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
tsf1_path = os.path.join(output_dir, 'normalized_data2.tsv')
# tsf1_path = "normalized_data.tsv"  # Prvý dataset (váš nový formát)
# tsf2_path = r"C:\Users\lubom\Desktop\stu\7sem\vinf\zadanie1\scripts\cleaned_json_data.tsv"

tsf2_path = r'D:\vinf\wiki\wiki_cleaned.tsv'

# Kľúče pre zlučovanie po normalizácii na malé písmená
TSF1_TITLE_KEY = "name"
TSF1_AUTHOR_KEY = "author"

TSF2_TITLE_KEY = "nazov"
TSF2_AUTHOR_KEY = "artist"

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
# NAČÍTANIE A PRÍPRAVA DÁT (UPRAVENÉ PRE UNIKÁTNY INDEX)
# ====================================================================

def load_and_prepare_data(path: str) -> pd.DataFrame:
    """Načíta TSV súbor, normalizuje názvy stĺpcov, ošetrí dáta a vyčistí kľúčové stĺpce.
       Pridáva stĺpec 'unique_index' pre stabilné zlučovanie."""
    try:
        df = pd.read_csv(path, sep="\t")
        df.columns = df.columns.str.strip().str.lower()
        df = df.fillna("")
        
        # Určenie kľúčov pre konkrétny dataset
        is_tsf1 = (path == tsf1_path)
        title_key = TSF1_TITLE_KEY if is_tsf1 else TSF2_TITLE_KEY
        author_key = TSF1_AUTHOR_KEY if is_tsf1 else TSF2_AUTHOR_KEY

        for key in [title_key, author_key]:
            if key in df.columns:
                df[f'{key}_clean'] = df[key].apply(clean_text)
            else:
                print(f"CHYBA: V súbore {path} chýba stĺpec {key}!")
                return pd.DataFrame()
        
        # Pridanie unikátneho indexu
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
# FUZZY IDENTIFIKÁCIA VŠETKÝCH POTENCIÁLNYCH ZHÔD (NOVÁ FUNKCIA)
# ====================================================================

def find_all_potential_matches(tsf1: pd.DataFrame, tsf2: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """
    Identifikuje VŠETKY potenciálne zhodné riadky na základe váženého skóre 
    a vracia DataFrame s indexmi a skóre.
    """
    if tsf1.empty or tsf2.empty:
        return pd.DataFrame()
        
    matches: List[Dict[str, Any]] = []

    # Zoznamy vyčistených hodnôt TSF2
    tsf2_titles_choices = tsf2[f'{TSF2_TITLE_KEY}_clean'].tolist()
    tsf2_author_clean_values = tsf2[f'{TSF2_AUTHOR_KEY}_clean'].tolist() 
    tsf2_unique_indices = tsf2['unique_index'].tolist()

    for idx1, row1 in tsf1.iterrows():
        title1_clean = row1[f'{TSF1_TITLE_KEY}_clean']
        author1_clean = row1[f'{TSF1_AUTHOR_KEY}_clean']

        if not title1_clean and not author1_clean:
            continue

        # Krok A: Nájdenie VŠETKÝCH POTENCIÁLNYCH ZHÔD pre názov v TSF2
        # Použijeme nízky hrubý prah (60), aby sme neprehliadli kandidátov.
        title_matches: List[Tuple[str, float, int]] = process.extract(
            title1_clean, 
            tsf2_titles_choices, 
            scorer=fuzz.token_set_ratio, 
            limit=None, 
            score_cutoff=60 
        )
        
        if not title_matches:
            continue

        # Krok B: Pre všetky potenciálne zhody vypočítame VÁŽENÉ skóre
        for title_match in title_matches:
            title_score = title_match[1]
            tsf2_list_index = title_match[2] 
            
            author2_clean = tsf2_author_clean_values[tsf2_list_index]
            tsf2_unique_index = tsf2_unique_indices[tsf2_list_index]
            
            author_score = fuzz.token_set_ratio(author1_clean, author2_clean)

            combined_score = (WEIGHT_TITLE * title_score) + (WEIGHT_AUTHOR * author_score)
            
            # Krok C: Uložíme KAŽDÚ ZGODU, ktorá prejde FINÁLNYM prahom
            if combined_score >= threshold:
                matches.append({
                    "tsf1_index": row1['unique_index'], 
                    "tsf2_index": tsf2_unique_index,
                    "combined_score": round(combined_score, 2)
                })

    return pd.DataFrame(matches)

# ====================================================================
# FUZZY IDENTIFIKÁCIA ZHODY PRE ZLUČOVANIE (ÚPLNE NOVÁ FUNKCIA)
# ====================================================================

def find_match_indices(tsf1: pd.DataFrame, tsf2: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """
    Identifikuje zhodné riadky na základe váženého skóre a vracia DataFrame s indexmi a skóre.
    """
    if tsf1.empty or tsf2.empty:
        # Vráti prázdny DataFrame, ak sú vstupy prázdne
        return pd.DataFrame()
        
    matches: List[Dict[str, Any]] = []

    # Zoznamy vyčistených hodnôt TSF2 pre rýchlejší rapidfuzz
    tsf2_titles_choices = tsf2[f'{TSF2_TITLE_KEY}_clean'].tolist()
    tsf2_author_clean_values = tsf2[f'{TSF2_AUTHOR_KEY}_clean'].tolist() 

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

        # Získanie indexu TSF2 z listu choices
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
                # Mapujeme index z TSF1 s indexom z TSF2
                "tsf1_index": row1['unique_index'], 
                "tsf2_index": tsf2_unique_index,
                "combined_score": round(combined_score, 2)
            })

    return pd.DataFrame(matches)

# POZNÁMKA: Pôvodné volanie funkcie 'match_titles_and_authors' sa už nepoužíva,
# nahradí ho 'find_match_indices' vo finálnom bloku kódu.
# ====================================================================
# HLAVNÝ PROCES (UPRAVENÝ PRE FULL OUTER JOIN + ONE-TO-ONE)
# ====================================================================
# ====================================================================
# HLAVNÝ PROCES (OPRAVENÝ: TYPOVÁ KONVERZIA A EFEKTÍVNY MERGE)
# ====================================================================

if not tsf1.empty and not tsf2.empty:
    print(f"\n🚀 Spúšťam fuzzy identifikáciu zhôd s prahom: {COMBINED_THRESHOLD}")
    
    # 1. Identifikácia VŠETKÝCH potenciálnych zhôd
    all_potential_matches_df = find_all_potential_matches(tsf1.copy(), tsf2.copy(), COMBINED_THRESHOLD)
    
    # 2. GREEDY VÝBER (ONE-TO-ONE)
    final_one_to_one_matches = []
    used_tsf1_indices = set()
    used_tsf2_indices = set()

    if not all_potential_matches_df.empty:
        sorted_matches = all_potential_matches_df.sort_values(by='combined_score', ascending=False)

        for _, row in sorted_matches.iterrows():
            tsf1_idx = int(row['tsf1_index']) # Uistenie sa, že je to int
            tsf2_idx = int(row['tsf2_index']) 
            
            if tsf1_idx not in used_tsf1_indices and tsf2_idx not in used_tsf2_indices:
                final_one_to_one_matches.append({
                    "tsf1_index": tsf1_idx,
                    "tsf2_index": tsf2_idx,
                    "score": row['combined_score']
                })
                used_tsf1_indices.add(tsf1_idx)
                used_tsf2_indices.add(tsf2_idx)

    match_indices_df = pd.DataFrame(final_one_to_one_matches)
    print(f"Nájdených striktne 1:1 zhôd: {len(match_indices_df)}")

    # ----------------------------------------------------------------
    # Krok 3: PRÍPRAVA NA MERGE (OPRAVA DÁTOVÝCH TYPOV)
    # ----------------------------------------------------------------
    
    # Odstránenie pomocných 'clean' stĺpcov
    tsf1_clean = tsf1.drop(columns=[c for c in tsf1.columns if '_clean' in c], errors='ignore')
    
    # Premenovanie stĺpcov TSF2, aby nekolidovali, ale boli jasné pre zlúčenie
    # (Názvy si ponecháme dočasne iné, zlúčime ich až nakoniec)
    tsf2_cols_map = {
        TSF2_TITLE_KEY: 'title_tsf2', 
        TSF2_AUTHOR_KEY: 'author_tsf2',
        'type': 'type_tsf2',
        'medium': 'medium_tsf2',
        # Pridajte ďalšie, ak treba
    }
    tsf2_renamed = tsf2.drop(columns=[c for c in tsf2.columns if '_clean' in c], errors='ignore').rename(columns=tsf2_cols_map)

    # Spojenie type + medium v TSF2 do jedného poľa
    tsf2_renamed["merged_media_tsf2"] = (
        tsf2_renamed["type_tsf2"].fillna("") + " " + tsf2_renamed["medium_tsf2"].fillna("")
    ).str.strip()

    # Nahradiť prázdne stringy NaN, aby sa COALESCE správal správne
    tsf2_renamed["merged_media_tsf2"] = tsf2_renamed["merged_media_tsf2"].replace("", pd.NA)
    # --- KRITICKÁ OPRAVA: POUŽITIE 'Int64' PRE INDEXY ---
    # Int64 (s veľkým I) v pandase dovoľuje NaN aj Integery v jednom stĺpci bez konverzie na float.
    
    # A. Pridanie informácie o zhode do TSF1
    if not match_indices_df.empty:
        tsf1_with_match = pd.merge(tsf1_clean, match_indices_df, left_on='unique_index', right_on='tsf1_index', how='left')
    else:
        tsf1_with_match = tsf1_clean.copy()
        tsf1_with_match['tsf2_index'] = None

    # B. Konverzia kľúčov na bezpečný typ pre merge
    tsf1_with_match['tsf2_index'] = tsf1_with_match['tsf2_index'].astype("Int64")
    tsf2_renamed['unique_index'] = tsf2_renamed['unique_index'].astype("Int64")

    # ----------------------------------------------------------------
    # Krok 4: FULL OUTER JOIN
    # ----------------------------------------------------------------
    
    print("Vykonávam Full Outer Join...")
    final_merged_df = pd.merge(
        tsf1_with_match,
        tsf2_renamed,
        left_on='tsf2_index',   # Kľúč z TSF1 (ktorý ukazuje na TSF2)
        right_on='unique_index',# Kľúč z TSF2
        how='outer',
        suffixes=('', '_drop')  # Konfliktné stĺpce označíme na vyhodenie
    )

    # Vyčistenie technických stĺpcov
    final_merged_df.drop(columns=['unique_index', 'unique_index_drop', 'tsf1_index', 'tsf2_index'], errors='ignore', inplace=True)

    # ----------------------------------------------------------------
    # Krok 5: COALESCE (INTELIGENTNÉ DOPLNENIE CHÝBAJÚCICH DÁT)
    # ----------------------------------------------------------------
    # Teraz máme riadky zarovnané. Ak bol riadok len v TSF2, stĺpce z TSF1 (napr. 'name') sú NaN.
    # Musíme ich doplniť z 'title_tsf2'.
    
    # Pre istotu prevedieme prázdne stringy na NaN, aby fillna fungovala správne
    final_merged_df = final_merged_df.replace(r'^\s*$', pd.NA, regex=True)

    # Mapa stĺpcov: Kam (TSF1 kľúč) <- Odkiaľ (TSF2 dočasný kľúč)
    COALESCE_MAPPING = {
        TSF1_TITLE_KEY: 'title_tsf2',
        TSF1_AUTHOR_KEY: 'author_tsf2',
        'media': 'merged_media_tsf2'
    }

    for target_col, source_col in COALESCE_MAPPING.items():
        if target_col in final_merged_df.columns and source_col in final_merged_df.columns:
            # fillna: Ak je hodnota v target_col NaN, zoberie z source_col. Inak nechá pôvodnú.
            final_merged_df[target_col] = final_merged_df[target_col].fillna(final_merged_df[source_col])
            
            # Odstránime pomocný source stĺpec
            final_merged_df.drop(columns=[source_col], inplace=True)

            # =================================================================
            # Spojenie stĺpcov 'date' (tsf1) a 'year' (tsf2) do jedného stĺpca 'date'
            # =================================================================
            if 'date' in final_merged_df.columns and 'year' in final_merged_df.columns:
                # Preferujeme hodnoty z tsf1 ('date'), ak sú NaN, vezmeme 'year' z tsf2
                final_merged_df['date'] = final_merged_df['date'].fillna(final_merged_df['year'])
                # Odstránime dočasný stĺpec 'year'
                final_merged_df.drop(columns=['year'], inplace=True)

    # Voliteľné: Ak chcete odstrániť riadky, ktoré nemajú ANI názov ANI autora (úplný odpad)
    # final_merged_df.dropna(subset=[TSF1_TITLE_KEY, TSF1_AUTHOR_KEY], how='all', inplace=True)
    final_merged_df.drop(columns=["type_tsf2", "medium_tsf2"], errors="ignore", inplace=True)

    # Uloženie
    output_match_path = os.path.join(output_dir, "final_merged_data_fixed2.tsv")
    final_merged_df.to_csv(output_match_path, sep="\t", index=False, encoding='utf-8')
    
    print(f"\nHOTOVO. Dáta úspešne spojené.")
    print(f"Výsledný súbor: {output_match_path}")
    print(f"Počet riadkov: {len(final_merged_df)}")
    print("Ukážka dát (hlavička):")
    print(final_merged_df[[TSF1_TITLE_KEY, TSF1_AUTHOR_KEY]].head(10))

else:
    print("\nCHYBA: Vstupné datasety sú prázdne.")