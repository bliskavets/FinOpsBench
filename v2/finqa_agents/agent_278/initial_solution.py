import argparse
import re
import sys

# Scenario description and table (embedded for the purpose of the deterministic script)
SCENARIO = """
cross-border outstandings to countries in which we do business which amounted to at least 1% ( 1 % ) of our consolidated total assets were as follows as of december 31 : 2007 2006 2005 ( in millions ) .

----
Table:

|( in millions )|2007|2006|2005|
|-|-|-|-|
|united kingdom|$ 5951|$ 5531|$ 2696|
|canada|4565|2014|1463|
|australia|3567|1519|1441|
|netherlands|2014|2014|992|
|germany|2944|2696|4217|
|total cross-border outstandings|$ 17027|$ 9746|$ 10809|
----

the total cross-border outstandings presented in the table represented 12% ( 12 % ) , 9% ( 9 % ) and 11% ( 11 % ) of our consolidated total assets as of december 31 , 2007 , 2006 and 2005 , respectively .
"""


def extract_cross_border_2006(text: str) -> float:
    """Extract the total cross-border outstanding value for 2006 (in millions)."""
    # Look for the row that starts with "total cross-border outstandings"
    pattern = re.compile(r"total\s+cross-border\s+outstandings\|([^\n]+)")
    match = pattern.search(text.lower())
    if not match:
        raise ValueError("Could not locate total cross-border row.")

    # The captured group will contain columns separated by '|', e.g. '$ 17027|$ 9746|$ 10809|'
    cols = match.group(1).split('|')
    # After the row heading there are three year columns: 2007, 2006, 2005
    if len(cols) < 3:
        raise ValueError("Unexpected row format for cross-border totals.")

    col_2006_raw = cols[1].strip()  # index 0 -> 2007, index 1 -> 2006
    # Remove any currency symbols, commas and whitespace
    value_str = re.sub(r"[^0-9.]+", "", col_2006_raw)
    return float(value_str)


def extract_percentage_2006(text: str) -> float:
    """Extract the percentage that cross-border outstandings represent of total assets for 2006."""
    # Find the sentence that contains "represented" and three percentages
    sent_pattern = re.compile(r"represented\s+([^\.]*)\.", re.IGNORECASE)
    sent_match = sent_pattern.search(text)
    if not sent_match:
        raise ValueError("Could not find the percentages sentence.")

    sentence_fragment = sent_match.group(1)
    # Extract all percentage numbers (e.g. 12, 9, 11)
    percents = re.findall(r"(\d+(?:\.\d+)?)\s*%", sentence_fragment)
    if len(percents) < 3:
        raise ValueError("Could not extract all three percentages.")

    # Order provided is 2007, 2006, 2005 respectively. So index 1 is 2006.
    pct_2006 = float(percents[1])
    return pct_2006


def compute_total_assets(cross_border: float, percent: float) -> float:
    """Compute total consolidated assets given cross-border amount and percentage."""
    return cross_border / (percent / 100.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    try:
        cross_border_2006 = extract_cross_border_2006(SCENARIO)
        percent_2006 = extract_percentage_2006(SCENARIO)
        total_assets_2006 = compute_total_assets(cross_border_2006, percent_2006)
        # Round to one decimal place as in the expected answer
        answer = f"{total_assets_2006:.1f}"
    except Exception as e:
        answer = f"Error: {e}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()