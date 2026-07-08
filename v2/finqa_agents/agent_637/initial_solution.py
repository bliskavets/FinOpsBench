import argparse
import re
import textwrap
from typing import Dict

SCENARIO = textwrap.dedent(
    """
    we operated the following factory stores as of march 29 , 2014: .

    ----
    Table:

    |location|factory stores|
    |-|-|
    |the americas|150|
    |europe|50|
    |asia ( a )|35|
    |total|235|
    ----
    """
)


def _extract_table_block(s: str) -> str:
    """Return the substring that represents the markdown table – the text that
    appears *between* the first two occurrences of a line consisting solely of
    "----" (optionally padded with whitespace). Returns an empty string if no
    such block exists.
    """
    # Normalise the delimiter lines (they may have surrounding whitespace)
    delimiter_indices = [m.start() for m in re.finditer(r"^\s*----\s*$", s, re.MULTILINE)]
    if len(delimiter_indices) < 2:
        return ""

    first_delim_end = s.find("\n", delimiter_indices[0]) + 1
    second_delim_start = delimiter_indices[1]
    return s[first_delim_end:second_delim_start]


def extract_table_data(scenario: str) -> Dict[str, int]:
    """Parse the markdown-like table from *scenario* and return a mapping
    {location(lower-cased): store_count}.
    """
    table_block = _extract_table_block(scenario)
    if not table_block:
        return {}

    rows = []
    for line in table_block.strip().splitlines():
        line = line.strip()
        # Ignore divider row and any non-row lines
        if not line or line.startswith("|-") or line.lower().startswith("table"):
            continue
        if line.count("|") < 2:
            continue
        rows.append(line)

    data: Dict[str, int] = {}
    for row in rows:
        # Trim leading/trailing pipe, then split
        parts = [cell.strip() for cell in row.strip("|").split("|")]
        if len(parts) != 2:
            continue
        loc, cnt_raw = parts
        if loc.lower() == "location":
            # header row – skip
            continue
        m = re.search(r"(\d+)", cnt_raw.replace(",", ""))
        if m:
            data[loc.lower()] = int(m.group(1))
    return data


def calculate_percentage(part: int, total: int) -> str:
    """Return *part / total* expressed as a whole-number percentage string."""
    if total == 0:
        raise ValueError("Total cannot be zero when calculating percentage.")
    percentage = round(part / total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    table_data = extract_table_data(SCENARIO)
    if not table_data:
        raise RuntimeError("Failed to parse table data from scenario text.")

    # Locate keys (case-insensitive) for Americas and Total rows
    americas_key = next((k for k in table_data if "americas" in k), None)
    total_key = next((k for k in table_data if k.strip().lower() == "total"), None)

    if americas_key is None or total_key is None:
        raise KeyError("Required rows ('the americas' and/or 'total') not found in table.")

    americas_count = table_data[americas_key]
    total_count = table_data[total_key]

    answer = calculate_percentage(americas_count, total_count)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
