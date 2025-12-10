import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, regexp_extract
from pyspark.sql.types import StringType

# 1. Konfigurácia a Inicializácia Spark Session
spark = SparkSession.builder \
    .appName("WikiDumpExtractor_Debug") \
    .getOrCreate()

# Definovanie vstupnej a výstupnej cesty
#input_path = "D:/vinf/wiki/enwiki-latest-pages-articles.xml"
input_path = "D:/vinf/wiki/wiki_quick_spark_sample.xml"

output_dir = os.path.dirname(input_path)
output_path = os.path.join(output_dir, "wiki_extracted_data.csv")

print(f"Vstupná cesta: {input_path}")
print(f"Výstupná cesta: {output_path}")

try:
    # 2. Načítanie XML súboru s spark-xml (Len Transformácia)
    print("\n[Krok 1/4] Načítavam XML súbor...")
    wiki_df = spark.read \
        .format("com.databricks.spark.xml") \
        .option("rowTag", "page") \
        .load(input_path)

    # 3. Extrakcia kľúčových polí a Filmovanie (Len Transformácia)
    print("[Krok 2/4] Aplikujem filtre a vyberám stĺpce 'nazov' a 'wiki_text'...")
    pages_df = wiki_df.select(
        col("title").alias("nazov"),
        col("revision.text._VALUE").alias("wiki_text")
    ).filter(col("wiki_text").isNotNull())

    # --- KONTROLNÝ BOD 1: Vynútenie spracovania a Kontrola počtu riadkov ---
    # Táto akcia VYNÚTI Spark, aby prečítal a prefiltroval dáta.
    print("      -> Kontrola 1: Vynucujem načítanie a počítam riadky...")
    pocet_stranok = pages_df.count()
    print(f"      -> Načítaný a vyfiltrovaný počet stránok: {pocet_stranok} (Ak tu kód zlyhá, je problém v načítaní alebo inicializácii)")
    print("      -> Kontrola 1 ÚSPEŠNÁ.")

    # 4. Extrakcia úvodného info pomocou Regex (Transformácia)
    print("\n[Krok 3/4] Aplikujem extrakciu úvodného info pomocou Regex...")
    extracted_df = pages_df.withColumn(
        "zaciatocne_info",
        regexp_extract(col("wiki_text"), r"\{\{([^\n\}]*)\}\}", 1)
    )

    # --- KONTROLNÝ BOD 2: Vynútenie spracovania a Testovanie vzorky ---
    # Táto akcia VYNÚTI Spark, aby vykonal aj náročnú REGEX extrakciu na malej vzorke.
    print("      -> Kontrola 2: Vynucujem REGEX extrakciu a testujem vzorku dát...")
    test_rows = extracted_df.limit(5).collect()
    print("      -> Vzorka extrahovaných dát (5 riadkov):")
    for row in test_rows:
        print(f"         - Názov: {row['nazov']} | Info: {row['zaciatocne_info'][:50]}...")
        
    print("      -> Kontrola 2 ÚSPEŠNÁ. (Ak tu kód zlyhá, je problém v Regex)")

    # 5. Uloženie výsledkov (Finálna Akcia)
    print("\n[Krok 4/4] Ukladám finálne výsledky do CSV...")
    
    # Pre vizuálnu kontrolu (ak je spustená)
    extracted_df.select("nazov", "zaciatocne_info").show(truncate=False)
    
    # Skúste použiť menšiu dávku dát na testovanie pred spustením celého dumpu
    # Ak chcete otestovať, nahraďte 'extracted_df' týmto:
    # test_df = extracted_df.sample(False, 0.01, seed=42) # 1% náhodná vzorka
    
    extracted_df.select("nazov", "zaciatocne_info") \
        .write \
        .mode("overwrite") \
        .option("header", "true") \
        .csv(output_path)
    
    print(f"\n Extrakcia bola dokončená. Dáta boli uložené do priečinka: {output_path}")

except Exception as e:
    print(f" Nastala chyba počas spracovania: {e}")
    # Tu môžete pridať logiku pre uloženie chybových dát, ak je to potrebné

finally:
    # 6. Ukončenie Spark Session
    spark.stop()