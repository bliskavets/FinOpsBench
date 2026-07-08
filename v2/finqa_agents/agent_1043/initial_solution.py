import argparse
import re

# Scenario description and table data embedded for computation
SCENARIO_TABLE = [
    ("balance as of december 31 2016", "$ 572764"),
    ("goodwill resulting from acquisitions", "90218"),
    ("effect of foreign currency translation", "3027"),
    ("balance as of december 30 2017", "666009"),
    ("effect of foreign currency translation", "-3737 ( 3737 )"),
    ("balance as of december 29 2018", "$ 662272"),
]

def _clean_number(raw: str) -> float:
    """Convert a raw string containing a number with possible symbols to float."""
    # remove dollar signs, commas, parentheses, spaces
    # handle negatives enclosed in parentheses
    raw = raw.strip()
    # if parentheses indicate negative value e.g. ( 3737 ) or (3737)
    neg = False
    if raw.startswith("(") and raw.endswith(")"):
        neg = True
        raw = raw[1:-1]
    # remove any non digit / dot / minus characters
    cleaned = re.sub(r"[^0-9.\-]", "", raw)
    if cleaned == "":
        return 0.0
    value = float(cleaned)
    if neg:
        value = -value
    return value

def compute_percentage_increase():
    opening_balance_2016 = None
    closing_balance_2017 = None

    for label, value_str in SCENARIO_TABLE:
        norm_label = label.lower().strip()
        if norm_label.startswith("balance as of december 31 2016"):
            opening_balance_2016 = _clean_number(value_str)
        elif norm_label.startswith("balance as of december 30 2017"):
            closing_balance_2017 = _clean_number(value_str)

    if opening_balance_2016 is None or closing_balance_2017 is None:
        raise ValueError("Required balances not found in the table")

    percentage_increase = (closing_balance_2017 - opening_balance_2016) / opening_balance_2016 * 100
    # round to one decimal place as in expected answer 16.3%
    return round(percentage_increase, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    answer = compute_percentage_increase()
    # Write the answer as a string with percentage sign
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(f"{answer}%")

if __name__ == "__main__":
    main()