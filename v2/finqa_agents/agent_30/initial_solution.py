import re
import argparse

def extract_total_trade_receivables(table_text: str):
    """Return the 2016 and 2015 total trade receivables as floats."""
    # Find the row that starts with a pipe followed by optional spaces and the exact text
    pattern = re.compile(r"\|\s*total trade receivables\s*\|([^|]+)\|([^|]+)\|", re.IGNORECASE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Row for total trade receivables not found")
    # Clean the captured values (remove $ , commas, spaces, parentheses etc.)
    def clean(value):
        value = value.replace("$", "")
        value = value.replace(",", "")
        value = value.strip()
        # remove enclosing parentheses which would denote negatives in accounting tables
        if value.startswith('(') and value.endswith(')'):
            value = '-' + value[1:-1]
        # finally convert to float
        return float(value)
    val_2016 = clean(match.group(1))
    val_2015 = clean(match.group(2))
    return val_2016, val_2015

def compute_percentage_change(new_value: float, old_value: float) -> float:
    return (new_value - old_value) / old_value * 100


def main():
    scenario_text = """
fidelity national information services , inc .
... (full scenario omitted for brevity in this code extract) ...
----
Table:

||2016|2015|
|-|-|-|
|trade receivables 2014 billed|$ 1452|$ 1546|
|trade receivables 2014 unbilled|228|201|
|total trade receivables|1680|1747|
|allowance for doubtful accounts|-41 ( 41 )|-16 ( 16 )|
|total trade receivables net|$ 1639|$ 1731|
----
."""
    # Extract the table section only (between the two ---- markers)
    table_match = re.search(r"----\s*Table:(.*?)----", scenario_text, re.DOTALL | re.IGNORECASE)
    if not table_match:
        raise ValueError("Table section not found in scenario text")
    table_text = table_match.group(1)

    total_2016, total_2015 = extract_total_trade_receivables(table_text)
    pct_change = compute_percentage_change(total_2016, total_2015)
    # Round to one decimal as per provided answer format (e.g., -3.8%)
    pct_change_rounded = round(pct_change, 1)
    answer = f"{pct_change_rounded}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output file path for the answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(result + "\n")
