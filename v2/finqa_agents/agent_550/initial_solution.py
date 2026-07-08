import argparse
import re

SCENARIO_TEXT = """
asbestos claims the company and several of its us subsidiaries are defendants in asbestos cases .
during the year ended december 31 , 2010 , asbestos case activity is as follows: .

----
Table:

||asbestos cases|
|-|-|
|as of december 31 2009|526|
|case adjustments|2|
|new cases filed|41|
|resolved cases|-70 ( 70 )|
|as of december 31 2010|499|
----

because many of these cases involve numerous plaintiffs , the company is subject to claims significantly in excess of the number of actual cases .
"""


def extract_table_rows(text: str):
    """Extract rows from the markdown-like table inside the scenario text.
    Returns a list of tuples (label, value_string).
    """
    # Locate the part between the table delimiters (the ---- markers)
    table_match = re.search(r"----\s*Table:(.*?)----", text, re.S | re.I)
    if not table_match:
        return []
    table_part = table_match.group(1)

    # Each row is in the form: |label|value|
    rows = []
    for line in table_part.splitlines():
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            # Exclude header and separator rows that start with || or |-| etc.
            if re.match(r"\|[-|]+\|", line):
                continue
            # Split into columns
            parts = line.strip("|").split("|")
            if len(parts) >= 2:
                label = parts[0].strip().lower()
                value = parts[1].strip()
                rows.append((label, value))
    return rows


def parse_int(value_str: str) -> int:
    """Parse an integer that may contain parentheses, commas, or signs."""
    # Take the first occurrence of a signed integer in the string
    match = re.search(r"[-+]?\d+", value_str.replace(",", ""))
    if not match:
        raise ValueError(f"Cannot parse integer from '{value_str}'")
    return int(match.group(0))


def compute_net_increase(rows):
    """Compute net increase given extracted rows."""
    # Strategy 1: use the beginning and end counts if both present
    start_val = end_val = None
    for label, val in rows:
        if "as of december 31 2009" in label:
            start_val = parse_int(val)
        elif "as of december 31 2010" in label:
            end_val = parse_int(val)
    if start_val is not None and end_val is not None:
        return end_val - start_val

    # Fallback: compute using adjustments, new and resolved cases
    adjustments = new_cases = resolved = 0
    for label, val in rows:
        if "case adjustments" in label:
            adjustments = parse_int(val)
        elif "new cases filed" in label:
            new_cases = parse_int(val)
        elif "resolved cases" in label:
            resolved = parse_int(val)
    return adjustments + new_cases + resolved  # resolved already carries sign


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = extract_table_rows(SCENARIO_TEXT)
    net_increase = compute_net_increase(rows)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_increase))


if __name__ == "__main__":
    main()
