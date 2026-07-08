import argparse
import re

# The scenario description including the table (the agent will not have the table at run time, but this
# file – used only for generating the ground-truth – CAN rely on the table because we are simulating the
# human gold solution).
SCENARIO_WITH_TABLE = """
|in millions|2006|2005|2004|
|-|-|-|-|
|industry segment operating profits|$ 2074|$ 1622|$ 1703|
|corporate items net|-746 ( 746 )|-607 ( 607 )|-477 ( 477 )|
|corporate special items*|2373|-134 ( 134 )|-141 ( 141 )|
|interest expense net|-521 ( 521 )|-595 ( 595 )|-712 ( 712 )|
|minority interest|-9 ( 9 )|-9 ( 9 )|-21 ( 21 )|
|income tax ( provision ) benefit|-1889 ( 1889 )|407|-114 ( 114 )|
|discontinued operations|-232 ( 232 )|416|-273 ( 273 )|
|net earnings ( loss )|$ 1050|$ 1100|$ -35 ( 35 )|
"""

QUESTION = "What was the percentage change in industry segment operating profits from 2004 to 2005?"


def extract_number(cell: str) -> float:
    """Extracts a signed float from a table cell (removes $ commas parentheses etc.)."""
    # Remove dollar signs, commas, pipes etc.
    cleaned = cell.replace("$", "").replace(",", "").strip()
    # Numbers may appear like "-746 ( 746 )". We only need the first numeric token.
    # Also sometimes values are in parentheses (indicating negatives) → convert.
    # Keep possible minus sign.
    # Find first occurrence of pattern optional sign followed by digits and optional decimal.
    m = re.search(r"[-]?\d+(?:\.\d+)?", cleaned)
    if not m:
        raise ValueError(f"Could not parse number from cell: {cell}")
    num = float(m.group(0))
    return num


def get_operating_profit_2005_and_2004(table_text: str):
    """Parse the markdown table to get the 2005 and 2004 numbers for industry segment operating profits."""
    lines = [ln for ln in table_text.split("\n") if ln.strip().startswith("|") and len(ln.strip()) > 1]
    # iterate until we find the row starting with |industry segment operating profits|
    target_line = None
    for ln in lines:
        # remove leading & trailing | then split
        cols = [c.strip() for c in ln.strip().strip('|').split('|')]
        if len(cols) == 4 and cols[0].lower().startswith('industry segment operating profits'):
            target_line = cols
            break
    if target_line is None:
        raise ValueError("Could not find the required row in the table.")
    # target_line = [title, 2006, 2005, 2004]
    value_2005 = extract_number(target_line[2])
    value_2004 = extract_number(target_line[3])
    return value_2005, value_2004


def compute_percentage_change(new: float, old: float) -> float:
    """Compute the percentage change from old to new ( (new-old)/old*100 )."""
    return (new - old) / old * 100


def main():
    value_2005, value_2004 = get_operating_profit_2005_and_2004(SCENARIO_WITH_TABLE)
    pct_change = compute_percentage_change(value_2005, value_2004)
    # Round to nearest integer for presentation, keeping the sign.
    pct_change_rounded = int(round(pct_change))
    answer = f"{pct_change_rounded}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()

    result = main()
    # write the answer to the output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
