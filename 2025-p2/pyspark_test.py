import os
import re
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf, regexp_extract
from pyspark.sql.types import StringType

# 1. Konfigurácia a Inicializácia Spark Session
# Nezabudnite pridať balík spark-xml (napr. pri spustení cez spark-submit)
# Príklad spustenia: spark-submit --packages com.databricks:spark-xml_2.12:0.17.0 your_script.py
spark = SparkSession.builder \
    .appName("WikiDumpExtractor") \
    .getOrCreate()

# Definovanie vstupnej a výstupnej cesty
# Cesta k vášmu súboru (mala by byť prístupná pre Spark, t.j. HDFS, S3 alebo lokálny súbor)
input_path = "D:/vinf/wiki/wiki_quick_spark_sample.xml"
# Výstupná cesta (do rovnakého priečinka)
output_dir = os.path.dirname(input_path)
output_path = os.path.join(output_dir, "wiki_extracted_data.csv")

print(f"Vstupná cesta: {input_path}")
print(f"Výstupná cesta: {output_path}")

# 2. Načítanie XML súboru s spark-xml
# Wiki dumpy sú špeciálne, musíme zamerať parser na `<page>` tag
try:
    wiki_df = spark.read \
        .format("com.databricks.spark.xml") \
        .option("rowTag", "page") \
        .load(input_path)
    
    # 3. Extrakcia kľúčových polí
    # Zaujíma nás: title (Názov stránky) a text (Obsah revízie)
    pages_df = wiki_df.select(
        col("title").alias("nazov"),
        col("revision.text._VALUE").alias("wiki_text")
    ).filter(col("wiki_text").isNotNull()) # Odfiltrovanie stránok bez obsahu (napr. redirecty)

    # pages_df.printSchema() # Zobrazenie schémy

    # 4. Extrakcia úvodného info (Short Description alebo Infobox) pomocou Regex
    
    # Cieľom je nájsť prvú šablónu (text v dvojitých zložených zátvorkách) 
    # v prvom riadku wiki_textu, pretože zvyčajne obsahuje krátky popis alebo infobox.
    
    # Použijeme regexp_extract na nájdenie textu medzi {{ a }}.
    # Regulárny výraz: r"\{\{([^\n\}]*)\}\}"
    # {{: Začiatok šablóny.
    # ([^\n\}]*): Skupina, ktorá zachytáva akýkoľvek znak (mimo nového riadku \n a uzavretej zátvorky \}).
    # \}\}: Koniec šablóny.
    
    extracted_df = pages_df.withColumn(
        "zaciatocne_info",
        regexp_extract(col("wiki_text"), r"\{\{([^\n\}]*)\}\}", 1)
    )

    # 5. Uloženie výsledkov
    # V Sparku sa súbory ukladajú do priečinka s viacerými časťami (`part-XXXXX`).
    # Uložíme to ako jeden CSV súbor.
    
    # Zobrazenie a uloženie
    extracted_df.select("nazov", "zaciatocne_info").show(truncate=False)
    
    extracted_df.select("nazov", "zaciatocne_info") \
        .write \
        .mode("overwrite") \
        .option("header", "true") \
        .csv(output_path)
    
    print(f"\n✅ Extrakcia bola dokončená. Dáta boli uložené do priečinka: {output_path}")

except Exception as e:
    print(f"🛑 Nastala chyba počas spracovania: {e}")

finally:
    # 6. Ukončenie Spark Session
    spark.stop()