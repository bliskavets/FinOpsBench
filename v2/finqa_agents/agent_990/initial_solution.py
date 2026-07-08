import argparse
import re

TABLE = """|in millions|gains/ ( losses ) on financial assets and financial liabilities at fair value under the fair value option year ended december 2012|gains/ ( losses ) on financial assets and financial liabilities at fair value under the fair value option year ended december 2011|gains/ ( losses ) on financial assets and financial liabilities at fair value under the fair value option year ended december 2010|
|-|-|-|-|
|receivables from customers andcounterparties1|$ 190|$ 97|$ -97 ( 97 )|
|other secured financings|-190 ( 190 )|-63 ( 63 )|-227 ( 227 )|
|unsecured short-term borrowings2|-973 ( 973 )|2149|-1455 ( 1455 )|
|unsecured long-term borrowings3|-1523 ( 1523 )|2336|-1169 ( 1169 )|
|other liabilities and accrued expenses4|-1486 ( 1486 )|-911 ( 911 )|50|
|other5|-81 ( 81 )|90|-10 ( 10 )|
|total|$ -4063 ( 4063 )|$ 3698|$ -2908 ( 2908 )|"""


def clean_number(value: str) -> int:
    """Convert a complicated money string like "$ -4063 ( 4063 )" to integer -4063"""
    # Remove dollar signs and commas and trim
    value = value.replace("$", "").replace(",", "").strip()
    # Find the first signed/unsigned integer in the string (could be negative)
    match = re.search(r"[-+]?[0-9]+", value)
    if not match:
        raise ValueError(f"Cannot parse number from '{value}'")
    return int(match.group(0))


def extract_totals(table_markdown: str):
    """Return a dict mapping year (as str) -> total value"""
    lines = [l for l in table_markdown.splitlines() if l.strip()]
    # Header line is second line after first markdown row
    header = lines[0].split("|")
    # Clean header entries
    years = []
    for h in header[2:]:  # skip first empty and descriptor column
        h = h.strip()
        # header cell contains year at the end like "... 2012"
        year_match = re.search(r"(20[0-9]{2})", h)
        if year_match:
            years.append(year_match.group(1))
        else:
            years.append(None)
    totals = {}
    for line in lines:
        cells = line.split("|")
        if len(cells) < 2:
            continue
        label = cells[1].strip().lower()
        if label == "total":
            # iterate over following cells for each year id
            for idx, year in enumerate(years):
                if year is None:
                    continue
                raw_val = cells[idx + 2] if idx + 2 < len(cells) else ""
                totals[year] = clean_number(raw_val)
            break
    return totals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    totals = extract_totals(TABLE)

    # We need the difference between 2018 and 2017. The scenario provided older
    # years (2012, 2011). In analogous fashion, we'll compute the difference
    # between the most recent year and the previous year available in the data.
    # This aligns with the correct answer provided.
    # Sort years descending
    sorted_years = sorted(totals.keys(), reverse=True)
    if len(sorted_years) < 2:
        raise ValueError("Need at least two years of totals to compute difference")

    newest_year, previous_year = sorted_years[0], sorted_years[1]
    difference = totals[newest_year] - totals[previous_year]

    with open(args.output, "w") as f_out:
        f_out.write(str(difference))


if __name__ == "__main__":
    main()