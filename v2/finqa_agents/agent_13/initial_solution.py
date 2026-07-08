import argparse
import re

SCENARIO_TEXT = """
entergy texas , inc .
management's financial discussion and analysis net revenue 2008 compared to 2007 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
following is an analysis of the change in net revenue comparing 2008 to 2007 .
amount ( in millions ) .

----
Table:

||amount ( in millions )|
|-|-|
|2007 net revenue|$ 442.3|
|volume/weather|-4.6 ( 4.6 )|
|reserve equalization|-3.3 ( 3.3 )|
|securitization transition charge|9.1|
|fuel recovery|7.5|
|other|-10.1 ( 10.1 )|
|2008 net revenue|$ 440.9|
----

"""

def extract_revenue(text: str, year: str) -> float:
    """Extract the numeric net revenue value for the specified year from the text."""
    # Regex pattern looks for something like "2007 net revenue|$ 442.3" or "2008 net revenue|$ 440.9"
    pattern = rf"{year}\s+net\s+revenue[^0-9$]*\$?\s*([0-9]+\.?[0-9]*)"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Net revenue for {year} not found in the scenario text.")
    return float(match.group(1))

def compute_percent_change(old: float, new: float) -> float:
    """Compute absolute percent change rounded to one decimal place."""
    change = abs((new - old) / old * 100)
    # Round to one decimal in the same way financial reports usually do
    return round(change, 1)

def main(output_path: str):
    rev_2007 = extract_revenue(SCENARIO_TEXT, "2007")
    rev_2008 = extract_revenue(SCENARIO_TEXT, "2008")
    pct_change = compute_percent_change(rev_2007, rev_2008)
    answer = f"{pct_change}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent change in net revenue between 2007 and 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
