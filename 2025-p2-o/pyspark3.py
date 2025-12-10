import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, regexp_extract, lit, when, concat_ws, lower, regexp_extract_all, array_join, trim

# 1. Konfigurácia a Inicializácia Spark Session
spark = SparkSession.builder \
    .appName("WikiDumpExtractorTSV_NewRegex") \
    .getOrCreate()

# Definovanie vstupnej a výstupnej cesty
input_path = "D:/vinf/wiki/enwiki-latest-pages-articles.xml"
output_dir = os.path.dirname(input_path)
output_path = os.path.join(output_dir, "wiki_extracted_data_tsv_v2") 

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

    # 3. Odfiltrovanie Redirectov
    filtered_df = pages_df.withColumn(
        "is_redirect",
        when(col("wiki_text").rlike("(?i)^\\s*#REDIRECT|^\\s*\\{\\{[Rr] (from|subst|...)"), lit(True))
        .otherwise(lit(False))
    ).filter(col("is_redirect") == False).drop("is_redirect")
    
    print(f"Počet stránok po odfiltrovaní redirectov: {filtered_df.count()}")
    
    # 4. Extrakcia úvodného info (zachované pre kontext)
    extracted_df = filtered_df.withColumn(
        "zaciatocne_info",
        regexp_extract(col("wiki_text"), r"\{\{[^|\n]+\|([^\}\n]+)\}\}", 1)
    )

    # 4.5. Filtrovanie podľa Artwork, Painting, Sculpture
    INFOBOX_PATTERN = r"(?i)\{\{\s*Infobox\s+(Artwork|Painting|Sculpture)"

    condition_info = (
        lower(col("zaciatocne_info")).contains("artwork") | 
        lower(col("zaciatocne_info")).contains("painting") | 
        lower(col("zaciatocne_info")).contains("sculpture")
    )
    condition_infobox = col("wiki_text").rlike(INFOBOX_PATTERN)

    final_filtered_df = extracted_df.filter(condition_info | condition_infobox)

    # --- 5. NOVÁ EXTRAKCIA PODĽA NOVÝCH REGEXOV ---

    # A. Jednoduché polia (Title, Year, Type, atď.)
    # Poznámka: [^\S\n] znamená "whitespace okrem nového riadku"
    SIMPLE_REGEXES = {
        "title_infobox": r"\|[^\S\n]*[t,T]itle[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "year":          r"\|[^\S\n]*[Y,y]ear[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "type":          r"\|[^\S\n]*[T,t]ype[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "medium":        r"\|[^\S\n]*[M,m]edium[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "caption":       r"\|[^\S\n]*[C,c]aption[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "height_m":      r"\|[^\S\n]*[H,h]eight_metric[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "width_m":       r"\|[^\S\n]*[W,w]idth_metric[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)",
        "city":          r"\|[^\S\n]*[C,c]ity[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)"
    }

    extraction_df = final_filtered_df

    # Aplikácia jednoduchých regexov
    for col_name, pattern in SIMPLE_REGEXES.items():
        extraction_df = extraction_df.withColumn(
            col_name, 
            trim(regexp_extract(col("wiki_text"), pattern, 1)) # Pridal som trim() pre čistotu
        )

    # B. Logika pre ARTIST (Priorita vs Fallback)
    # 1. Regex pre Infobox Artist
    regex_artist_main = r"\|[^\S\n]*[aA]rtists?[^\S\n]*=[^\S\n]*(\S[^\n|\|]*)"
    # 2. Regex pre Artist fallback (mimo infoboxu)
    regex_artist_fallback = r"artist[^\S\n]*\[\[([^\]]+)\]\]"

    extraction_df = extraction_df \
        .withColumn("artist_main", trim(regexp_extract(col("wiki_text"), regex_artist_main, 1))) \
        .withColumn("artist_fallback", trim(regexp_extract(col("wiki_text"), regex_artist_fallback, 1))) \
        .withColumn("artist", 
                    when(col("artist_main") != "", col("artist_main")) # Ak sme našli main, použi ho
                    .otherwise(col("artist_fallback"))) # Inak použi fallback

    # C. Viacnásobné výskyty (Default Sort a Categories)
    # Používame regexp_extract_all (Vyžaduje Spark 3.1+)
    # Výsledkom je pole (array), ktoré spojíme pomocou array_join do stringu
    
    # 1. Default Sort
    extraction_df = extraction_df.withColumn(
        "default_sort_arr", 
        regexp_extract_all(col("wiki_text"), lit(r"\{\{DEFAULTSORT:(.*?)\}\}"), 1)
    ).withColumn(
        "default_sort",
        array_join(col("default_sort_arr"), "; ") # Hodnoty oddelené bodkočiarkou
    )

    # 2. Categories
    extraction_df = extraction_df.withColumn(
        "categories_arr",
        regexp_extract_all(col("wiki_text"), lit(r"\[\[[C,c]ategory:(.*?)\]\]"), 1)
    ).withColumn(
        "categories",
        array_join(col("categories_arr"), "; ")
    )

    # 6. Finálny výber a uloženie
    # Definícia finálnych stĺpcov pre TSV
    # Poznámka: 'museum' som odstránil, lebo v nových regexoch nebolo definované
    FINAL_COLUMNS = [
        "nazov",        # Z pôvodného XML (page title)
        "artist",       # Kombinované pole
        "year", 
        "type", 
        "medium", 
        "caption",      # Nové pole
        "height_m", 
        "width_m", 
        "city", 
        "categories",   # Všetky výskyty
        "default_sort", # Všetky výskyty
        "zaciatocne_info" # Kontext
    ]
    
    final_df_to_save = extraction_df.select(*FINAL_COLUMNS) \
    .withColumn(
        "tsv_line",
        concat_ws("\t", *FINAL_COLUMNS)
    )
    
    # Ukážka pre kontrolu (voliteľné)
    # final_df_to_save.select("artist", "categories").show(5, truncate=False)

    final_df_to_save.select("tsv_line") \
    .write \
    .mode("overwrite") \
    .text(output_path)
    
    print(f"\nExtrakcia bola dokončená. Dáta (TSV) boli uložené do priečinka: {output_path}")

except Exception as e:
    print(f"Nastala chyba počas spracovania: {e}") 

finally:
    spark.stop()