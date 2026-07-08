import argparse
import re

SCENARIO_TABLE = """
|( $ in millions )|asset retirement obligations|
|-|-|
|balance at january 1 2009|$ 3|
|accretion expense|0|
|payment of asset retirement obligation|0|
|balance at december 31 2009|3|
|obligation relating to the future retirement of a facility|17|
|accretion expense|0|
|payment of asset retirement obligation|0|
|balance at december 31 2010|20|
|obligation relating to the future retirement of a facility|5|
|accretion expense|0|
|payment of asset retirement obligation|0|
|balance at december 31 2011|$ 25|
"""

def parse_value(raw: str) -> int:
    """Convert a raw cell value such as "$ 3" into an integer 3."""
    # Remove dollar sign, commas, whitespace
    cleaned = raw.replace("$", "").replace(",", "").strip()
    # Some cells may be empty – guard just in case
    if cleaned == "":
        return 0
    # Extract possible number with regex (handles e.g. "3" or "3.0")
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", cleaned)
    if not match:
        raise ValueError(f"Cannot parse numeric value from '{raw}'")
    return int(float(match.group()))


def get_balance_rows(table_str: str):
    """Return a list of tuples (description, value) for rows containing the word 'balance'."""
    balance_rows = []
    for line in table_str.splitlines():
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            # Split the markdown table row on '|', ignore first empty and last empty tokens
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) != 2:
                continue  # not a data row we expect
            description, value_raw = parts
            if "balance" in description.lower():
                balance_rows.append((description.lower(), parse_value(value_raw)))
    return balance_rows

def compute_net_increase(table_str: str) -> int:
    balance_rows = get_balance_rows(table_str)
    if not balance_rows:
        raise ValueError("No balance rows found in table")
    # Sort by chronology inferred from description: january balances earlier than december balances.
    # We'll assume the first occurrence is the opening balance, and the last occurrence is the closing balance.
    opening_balance = balance_rows[0][1]
    closing_balance = balance_rows[-1][1]
    return closing_balance - opening_balance


def main():
    parser = argparse.ArgumentParser(description="Compute net increase in ARO during the period.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    net_increase = compute_net_increase(SCENARIO_TABLE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_increase))


if __name__ == "__main__":
    main()
