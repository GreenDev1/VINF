import os
import re
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, regexp_extract, lit, when, concat_ws, lower

# 1. Konfigurácia a Inicializácia Spark Session
# Vytvorte SparkSession
spark = SparkSession.builder \
    .appName("WikiDumpExtractorTSV") \
    .getOrCreate()

# Definovanie vstupnej a výstupnej cesty
input_path = "D:/vinf/wiki/wiki_quick_spark_sample.xml"
output_dir = os.path.dirname(input_path)
# Zmena výstupného súboru na TSV
output_path = os.path.join(output_dir, "wiki_extracted_data_tsv") 

print(f"Vstupná cesta: {input_path}")
print(f"Výstupný priečinok: {output_path}")

# 2. Načítanie XML súboru
try:
    wiki_df = spark.read \
        .format("com.databricks.spark.xml") \
        .option("rowTag", "page") \
        .load(input_path)
    
    pages_df = wiki_df.select(
        col("title").alias("nazov"),
        col("revision.text._VALUE").alias("wiki_text")
    ).filter(col("wiki_text").isNotNull()) 

    # 3. Odfiltrovanie Redirectov (Presmerovaní)
    # Redirecty zvyčajne obsahujú šablónu #REDIRECT alebo {{R from X}} na začiatku.
    # Regulárny výraz hľadá reťazce ako #REDIRECT alebo {{R from ...}} na začiatku textu.
    
    # Pridanie stĺpca is_redirect pre ľahšie filtrovanie
    filtered_df = pages_df.withColumn(
        "is_redirect",
        # Hľadá reťazec začínajúci na #REDIRECT, alebo {{redirect}}, alebo {{R from ...}} (ignoruje case)
        when(col("wiki_text").rlike("(?i)^\\s*#REDIRECT|^\\s*\\{\\{[Rr] (from|subst|...)"), lit(True))
        .otherwise(lit(False))
    ).filter(col("is_redirect") == False).drop("is_redirect") # Odstránenie stĺpca redirect
    
    print(f"Pôvodný počet stránok (bez NULL textu): {pages_df.count()}")
    print(f"Počet stránok po odfiltrovaní redirectov: {filtered_df.count()}")
    
    # 4. Extrakcia úvodného info
    # Zachytáva prvú šablónu (napr. {{Short description|...}} alebo {{Infobox ...}})
    extracted_df = filtered_df.withColumn(
        "zaciatocne_info",
        regexp_extract(col("wiki_text"), r"\{\{([^\n\}]*)\}\}", 1)
    )
    # 4.5. NOVÝ KROK: FILTROVANIE podľa kritérií "Artwork, Painting, Sculpture"

    # Regulárny výraz pre Infobox, ktorý hľadá v celom 'wiki_text' (ignoruje case, DOTALL nie je potrebný v regexp_extract/rlike)
    # Hľadá: {{ Infobox (Artwork|Painting|Sculpture)
    INFOBOX_PATTERN = r"(?i)\{\{\s*Infobox\s+(Artwork|Painting|Sculpture)"

    # A. Podmienka 1: Stĺpec 'zaciatocne_info' obsahuje kľúčové slovo
    condition_info = (
        lower(col("zaciatocne_info")).contains("artwork") | 
        lower(col("zaciatocne_info")).contains("painting") | 
        lower(col("zaciatocne_info")).contains("sculpture")
    )

    # B. Podmienka 2: Pôvodný 'wiki_text' obsahuje požadovaný Infobox (použitím RLIKE/Regex)
    condition_infobox = col("wiki_text").rlike(INFOBOX_PATTERN)

    # Aplikovanie filtra: ulož záznam, ak platí PODMIENKA 1 ALEBO PODMIENKA 2
    final_filtered_df = extracted_df.filter(condition_info | condition_infobox)

    # --- NOVÁ SEKCIA: ROZŠÍRENÁ EXTRAKCIA POLÍ ---
    # 5. Extrakcia všetkých požadovaných polí pomocou regexp_extract

    # Definovanie názvov stĺpcov a ich zodpovedajúcich regulárnych výrazov
    # Pre infobox polia hľadáme vzor: | pole = hodnota
    EXTRACTION_FIELDS = {
        # Názvy regexov sú mierne upravené, aby boli kompatibilné so Spark SQL (bez re.compile)
        "title_infobox": r"\|\s*[t,T]itle\s*=\s*(.+)"
    }
    extraction_df = final_filtered_df

    # Aplikovanie regexp_extract pre každé pole
    for new_col_name, regex_pattern in EXTRACTION_FIELDS.items():
        # regexp_extract(column, pattern, group_index)
        # Group index 1 sa používa na získanie obsahu zachytávacej skupiny (.+) alebo (.*?)
        extraction_df = extraction_df.withColumn(
            new_col_name,
            regexp_extract(col("wiki_text"), regex_pattern, 1)
        )

    # Výsledný DataFrame obsahuje pôvodné stĺpce + všetky extrahované polia
    # Pre TITLE použijeme názov stránky ('nazov') a nie Infobox title ('title_infobox')
    FINAL_COLUMNS = ["nazov", "artist", "year", "type", "medium", 
                    "height_m", "width_m", 
                    "museum", "city", "categories", "default_sort", 
                    "introduction_text", "zaciatocne_info"] # Pridáme aj zaciatocne_info pre kontext
    
    # Použijeme možnosť 'sep' na nastavenie oddeľovača na TAB (\t)
    final_df_to_save = extraction_df.select(*FINAL_COLUMNS) \
    .withColumn(
        "tsv_line",
        concat_ws("\t", *FINAL_COLUMNS) # Spojenie všetkých stĺpcov do jedného riadku
    )
    # Zobrazenie ukážky
    # final_df.show(truncate=False) 
    
    final_df_to_save.select("tsv_line") \
    .write \
    .mode("overwrite") \
    .text(output_path)
    
    print(f"\nExtrakcia bola dokončená. Dáta (TSV) boli uložené do priečinka: {output_path}")

except Exception as e:
    # Oprava pre UnicodeEncodeError: Priamy výpis e (bez emoji)
    print(f"Nastala chyba počas spracovania: {e}") 

finally:
    # 6. Ukončenie Spark Session
    spark.stop()