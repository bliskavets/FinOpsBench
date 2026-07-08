import argparse
import re

TABLE = """
|obligation|payments due by period total|payments due by period less than 1year|payments due by period 1-3 years|payments due by period 3-5 years|payments due by period thereafter|
|-|-|-|-|-|-|
|short-term debt obligations|$ 26677|$ 26677|$ 2014|$ 2014|$ 2014|
|cash premium on convertible notes due march 2012 ( 1 )|23558|23558|2014|2014|2014|
|other commitments ( 2 )|5170|3398|1772|2014|2014|
|operating lease obligations|37788|8247|13819|9780|5942|
|contingent consideration for business combinations ( 3 )|59400|58400|1000|2014|2014|
|other long-term liabilities ( 4 )|34199|2683|769|146|30601|
|total ( 5 )|$ 186792|$ 122963|$ 17360|$ 9926|$ 36543|
"""


def parse_dollar(value: str) -> int:
    """Convert a string like "$ 26677" or "26677" into an int (dollars in thousands)."""
    # remove dollar sign, commas and whitespace
    clean = re.sub(r"[\$,]", "", value).strip()
    if clean == "":
        return 0
    return int(clean)


def extract_totals(table_markdown: str):
    """Return a mapping obligation -> total payments (int)"""
    lines = [ln for ln in table_markdown.split("\n") if ln.strip() and not ln.startswith("|-")]

    # skip header line
    header = lines[0]
    data_lines = lines[1:]

    totals = {}
    for ln in data_lines:
        parts = [p.strip() for p in ln.strip().strip('|').split('|')]
        if len(parts) < 2:
            continue
        obligation = parts[0].lower()
        total_val = parse_dollar(parts[1])
        totals[obligation] = total_val
    return totals


def calculate_percentage(value: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(value / total * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    totals = extract_totals(TABLE)

    # Identify operating lease obligations and overall total
    operating_lease_total = totals.get("operating lease obligations", 0)
    overall_total = totals.get("total ( 5 )", 0)

    percentage = calculate_percentage(operating_lease_total, overall_total)

    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()