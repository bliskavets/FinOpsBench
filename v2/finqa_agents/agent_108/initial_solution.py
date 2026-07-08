import argparse
import re

# The scenario description and table (extracted from the disclosure)
SCENARIO = """
|plan category|number of securities to be issued upon exercise of outstanding options warrants and rights ( a )|weighted- average exercise price of outstanding options warrants and rights ( b )|number of securities remaining available for futureissuance under equity compensation plans ( excluding securities reflected in column ( a ) ) ( c )||
|-|-|-|-|-|
|equity compensation plans approved by security holders:|5171000|$ 25|7779000|-1 ( 1 )|
|equity compensation plans not approved by security holders:|2014|2014|2014||
|total|5171000|$ 25|7779000|-1 ( 1 )|
"""


def extract_numbers_from_table(table_markdown: str):
    """Parses the markdown table and returns a dict keyed by plan category.
    Only numeric columns we need (outstanding & remaining) are extracted.
    """
    rows = [row for row in table_markdown.splitlines() if row.startswith("|")]
    data = {}
    for row in rows:
        # Skip header separator like |-| line
        if set(row.strip()) <= {"|", "-"}:
            continue
        parts = [cell.strip() for cell in row.strip("|\n").split("|")]
        if not parts:
            continue
        category = parts[0].lower()
        # We are interested only in rows with numeric values in the 2nd & 4th column.
        if len(parts) >= 4:
            # clean digits from the respective parts
            outstanding_raw = parts[1]
            remaining_raw = parts[3]
            # use regex to extract continuous digits (ignore commas, $ etc.)
            def to_int(text):
                match = re.search(r"(\d[\d,]*)", text)
                if not match:
                    return None
                return int(match.group(1).replace(",", ""))

            outstanding = to_int(outstanding_raw)
            remaining = to_int(remaining_raw)
            if outstanding is not None and remaining is not None:
                data[category] = {
                    "outstanding": outstanding,
                    "remaining": remaining,
                }
    return data


def compute_issued_portion(data: dict) -> float:
    """Given parsed data for plan categories, compute portion issued for approved securities."""
    key = "equity compensation plans approved by security holders:"
    if key not in data:
        raise ValueError("Approved securities row not found in data table")
    outstanding = data[key]["outstanding"]
    remaining = data[key]["remaining"]
    total_authorized = outstanding + remaining
    if total_authorized == 0:
        raise ValueError("Total authorized securities is zero, cannot compute portion")
    portion = outstanding / total_authorized
    return portion * 100  # as percentage


def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing portion of issued approved securities")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    parsed_data = extract_numbers_from_table(SCENARIO)
    issued_percentage = compute_issued_portion(parsed_data)

    # Format with one decimal place to replicate disclosure style
    answer = f"{issued_percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()