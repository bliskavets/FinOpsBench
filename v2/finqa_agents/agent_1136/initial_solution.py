import argparse
import re
from typing import Dict


def parse_markdown_table(table_markdown: str) -> Dict[str, Dict[str, int]]:
    """Very small markdown table parser that returns a nested dict:
    {row_header: {column_header: numeric_value, ...}, ...}
    Only the first integer (possibly signed) found in every cell will be taken.
    """
    lines = [ln.strip() for ln in table_markdown.strip().splitlines() if ln.strip()]
    # keep only lines that start and end with |
    lines = [ln for ln in lines if ln.startswith("|") and ln.endswith("|")]
    if len(lines) < 3:
        raise ValueError("Markdown table seems to be malformed or too short")

    header_cells = [c.strip() for c in lines[0].split("|")[1:-1]]  # skip empty split results
    data: Dict[str, Dict[str, int]] = {}

    for row_ln in lines[2:]:  # skip header and separator
        cells = [c.strip() for c in row_ln.split("|")[1:-1]]
        if not cells:
            continue
        row_header = cells[0].lower()
        data[row_header] = {}
        for col_name, cell in zip(header_cells[1:], cells[1:]):  # skip the first column (row header)
            match = re.search(r"-?\d+", cell.replace(",", ""))
            if match:
                val = int(match.group())
                data[row_header][col_name.strip()] = val
    return data


SCENARIO_TEXT = """
| |2011|2010|2009|
|-|-|-|-|
|beginning balance|$ 7632|$ 10640|$ -431 ( 431 )|
|foreign currency translation adjustments|5156|-4144 ( 4144 )|17343|
|income tax effect relating to translation adjustments forundistributed foreign earnings|-2208 ( 2208 )|1136|-6272 ( 6272 )|
|ending balance|$ 10580|$ 7632|$ 10640|
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    table_data = parse_markdown_table(SCENARIO_TEXT)

    # Retrieve the needed values (2011 column)
    fcta_row = table_data["foreign currency translation adjustments"]
    tax_row = table_data["income tax effect relating to translation adjustments forundistributed foreign earnings"]

    fcta_2011 = abs(fcta_row.get("2011", 0))
    tax_2011 = abs(tax_row.get("2011", 0))

    answer = "yes" if fcta_2011 > tax_2011 else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()