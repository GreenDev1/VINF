import pandas as pd

def check_tsv_file(path: str):
    print(f"\n--- Kontrola TSV: {path} ---")

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    if not lines:
        print("❌ Súbor je prázdny!")
        return

    # Očakávaný počet stĺpcov podľa hlavičky
    header = lines[0].rstrip("\n")
    expected_col_count = header.count("\t") + 1

    print(f"➡ Očakávaný počet stĺpcov: {expected_col_count}")
    print("➡ Začínam kontrolu...\n")

    bad_lines = []

    for i, line in enumerate(lines[1:], start=2):
        # Počet tabov v riadku
        tab_count = line.count("\t")
        col_count = tab_count + 1

        if col_count != expected_col_count:
            bad_lines.append((i, col_count, line.strip()))

    if bad_lines:
        print(f"❌ Nájdené riadky s nesprávnym počtom tabulátorov: {len(bad_lines)}\n")
        print("Ukážka prvých 10 chybných riadkov:\n")

        for row in bad_lines[:10]:
            print(f"Riadok {row[0]}: stĺpcov = {row[1]} (oč. {expected_col_count})")
            print(f"Obsah: {row[2]}")
            print("---")

        print("\n⚠ Odporúčanie: oprav tieto riadky → majú extra TAB, chýbajúci TAB alebo neuzavretý text.")
    else:
        print("✅ Súbor je čistý. Všetky riadky majú rovnaký počet stĺpcov.")

    print("\nHotovo.\n")


# ----------------------------------------------------
# SPUSTENIE – doplň cestu k tvojmu súboru
# ----------------------------------------------------

check_tsv_file(r"D:\vinf\wiki\wiki_cleaned.tsv")
