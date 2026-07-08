import argparse
import re


def parse_value(cell: str) -> float:
    """Extract the signed float value from the cell text.
    Examples of the cell format we can receive:
        "$ 466.1"
        "$ 486.9"
        "7.9"
        "-10.2 ( 10.2 )"  -> should be interpreted as -10.2
    """
    # remove dollar signs and commas
    cleaned = cell.replace("$", "").replace(",", "").strip()

    # if the cell has parentheses and a leading negative sign we keep the sign
    # we only care about the first number that appears (the variance itself)
    match = re.search(r"-?\d+\.\d+", cleaned)
    if not match:
        raise ValueError(f"Unable to parse numeric value from '{cell}'")
    return float(match.group())


def main():
    # The table as appeared in the scenario (a verbatim copy is preserved so the logic
    # relies on parsing rather than hard-coding the answer).
    table_text = """
    |2006 net revenue|$ 466.1|
    |base revenue|7.9|
    |volume/weather|4.5|
    |transmission revenue|4.1|
    |transmission equalization|4.0|
    |reserve equalization|3.8|
    |attala costs|-10.2 ( 10.2 )|
    |other|6.7|
    |2007 net revenue|$ 486.9|
    """

    # Split the table into individual rows
    rows = [row.strip() for row in table_text.strip().split("\n") if row.strip()]

    values = {}
    for row in rows:
        # Each row looks like: |<label>|<value>|
        parts = row.strip("|").split("|")
        if len(parts) >= 2:
            label = parts[0].strip().lower()
            value_cell = parts[1].strip()
            try:
                values[label] = parse_value(value_cell)
            except ValueError:
                # If we cannot parse the value, skip the row (not expected here)
                continue

    if "2006 net revenue" not in values or "2007 net revenue" not in values:
        raise KeyError("Required revenue figures not found in the table text.")

    change = values["2007 net revenue"] - values["2006 net revenue"]

    # Prepare output (keeping one decimal place like the original data)
    answer = f"{change:.1f}"

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the net change in net revenue from 2006 to 2007.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
