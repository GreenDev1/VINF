import re

# Čo chceme odstrániť ako celé substringy:
REMOVE_STRINGS = [
    "<! If after 1583 CE, use >",
    "<br >",
    "<ref name",
    "</ref>",
    "image_file",
    "<! remove date template if before 1583 CE >",
    "<!-- (i.e. in imperial units) -->",
    "<!-- (i.e. in metric units) -->",
    "Year",             # ak v stĺpci 'year', odporúčam skôr čistiť iba daný stĺpec
    "Wikipedia:",
    "File:",
    ".png",
    ".PNG",
    ".jpg",
    ".JPG",
    "Category:",
    "{{cite book",
]

# Znaky na odstránenie (escape-nuté pre regex)
REMOVE_CHARS = r"""(){}[\],.:\/|*`;\-=+'~"?><^%$#!–"""

# vytvorenie regexu pre odstránenie znakov
remove_chars_regex = "[" + re.escape(REMOVE_CHARS) + "]"


def clean_line(line: str) -> str:
    # odstránenie celých substringov
    for s in REMOVE_STRINGS:
        line = line.replace(s, " ")
    
    # odstránenie špeciálnych znakov
    line = re.sub(remove_chars_regex, " ", line)

    # zrušiť viacnásobné medzery
    line = re.sub(r"\s+", " ", line).strip()

    return line


def clean_tsv(input_path: str, output_path: str):
    with open(input_path, "r", encoding="utf-8") as fin, \
         open(output_path, "w", encoding="utf-8") as fout:

        for row in fin:
            # TSV musíme ponechať – rozdelíme, upravíme bunky, spojíme
            cols = row.rstrip("\n").split("\t")
            cleaned = [clean_line(c) for c in cols]
            fout.write("\t".join(cleaned) + "\n")


# --- spustenie ---
clean_tsv("D:/vinf/wiki/final_wiki_data.tsv", "D:/vinf/wiki/wiki_cleaned.tsv")
