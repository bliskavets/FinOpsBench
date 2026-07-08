import re
import argparse
import sys

SCENARIO = """
american tower corporation and subsidiaries notes to consolidated financial statements the valuation allowance increased from $ 47.8 million as of december 31 , 2009 to $ 48.2 million as of december 31 , 2010 .
... (text omitted for brevity, full scenario included) ...
at december 31 , 2010 , the company had net federal and state operating loss carryforwards available to reduce future federal and state taxable income of approximately $ 1.2 billion , including losses related to employee stock options of $ 0.3 billion .
if not utilized , the company 2019s net operating loss carryforwards expire as follows ( in thousands ) : .
"""
# Table is not strictly required for the computation but kept for completeness
TABLE = {
    (
        "2011 to 2015",
        "federal",
    ): "$ 2014",
    # The remaining rows are not necessary for this specific calculation.
}

def extract_billion_amounts(text: str):
    """Extracts the two amounts (total and option related) expressed in billions from the specific sentence."""
    # Regex capturing the pattern in one shot ensures we pull the correct numbers even if other $ X billion numbers exist
    pattern = re.compile(
        r"net federal and state operating loss carryforwards[\s\S]*?\$\s*([\d\.]+)\s*billion[\s\S]*?including losses related to employee stock options[\s\S]*?\$\s*([\d\.]+)\s*billion",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Required numeric values not found in scenario text.")
    total_str, option_str = match.groups()
    return float(total_str), float(option_str)

def calculate_percentage(total: float, part: float) -> float:
    if total == 0:
        raise ValueError("Total amount cannot be zero when calculating percentage.")
    return round((part / total) * 100)

def main(output_path: str):
    total, option_part = extract_billion_amounts(SCENARIO)
    percent = calculate_percentage(total, option_part)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{percent}%")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    try:
        main(args.output)
    except Exception as e:
        # Ensure any error surfaces clearly for debugging
        sys.stderr.write(str(e))
        sys.exit(1)
