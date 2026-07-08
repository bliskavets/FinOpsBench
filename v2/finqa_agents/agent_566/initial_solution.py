import argparse
import re
from pathlib import Path

SCENARIO_TEXT = r"""
entergy corporation and subsidiaries management 2019s financial discussion and analysis imprudence by the utility operating companies in their execution of their obligations under the system agreement .
see note 2 to the financial statements for discussions of this litigation .
in november 2012 the utility operating companies filed amendments to the system agreement with the ferc pursuant to section 205 of the federal power act .
...
----
Table:

||payments ( receipts ) ( in millions )|
|-|-|
|entergy louisiana|( $ 6.3 )|
|entergy mississippi|$ 4|
|entergy new orleans|$ 0.4|
|entergy texas|$ 1.9|
----
"""

def parse_table(text: str):
    """Parse the markdown-style table and return a dict: company -> amount (float)."""
    in_table = False
    data = {}
    for line in text.splitlines():
        if line.strip().startswith("Table:"):
            in_table = True
            continue
        if in_table:
            # Table ends when we hit a line without '|' or a markdown delimiter
            if line.strip().startswith("----"):
                break
            # skip header / delimiter rows
            if not line.strip().startswith("|"):
                continue
            if line.strip().startswith("|-"):
                continue
            # split the row
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) != 2:
                continue
            company, value_str = parts
            amount = _parse_amount(value_str)
            data[company.lower()] = amount
    return data

def _parse_amount(val: str) -> float:
    """Convert the string amount such as '( $ 6.3 )' or '$ 4' or '$ 1.9' to float."""
    val = val.strip()
    negative = False
    if val.startswith('(') and val.endswith(')'):
        negative = True
        val = val[1:-1]  # remove parentheses
    # remove currency symbols and commas and spaces
    val = val.replace('$', '').replace(',', '').strip()
    # find first number in the string
    match = re.search(r"-?[0-9]*\.?[0-9]+", val)
    if not match:
        raise ValueError(f"Unable to parse monetary value from '{val}'")
    num = float(match.group())
    if negative:
        num = -num
    return num

def compute_percentage(data: dict, numerator_entity: str, denominator_entity: str, decimals: int = 1) -> str:
    numerator = data[numerator_entity.lower()]
    denominator = data[denominator_entity.lower()]
    if denominator == 0:
        raise ZeroDivisionError("Denominator amount is zero; cannot compute percentage.")
    percentage = numerator / denominator * 100
    formatted = f"{percentage:.{decimals}f}%"
    return formatted

def main(output_path: Path):
    table_data = parse_table(SCENARIO_TEXT)
    answer = compute_percentage(table_data, "entergy new orleans", "entergy texas", decimals=1)
    output_path.write_text(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage and write it to a file.")
    parser.add_argument("--output", type=Path, required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
