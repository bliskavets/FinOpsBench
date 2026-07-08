import argparse, re, sys, json, os

def extract_amount(line: str) -> float:
    """Extract the first floating number in a table line."""
    # remove commas
    line = line.replace(",", "")
    # find first number pattern like 261.0 or 359.1
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", line)
    if not m:
        raise ValueError(f"No number found in line: {line}")
    return float(m.group(1))


def compute_percentage(table_text: str) -> int:
    long_term_debt_amount = None
    total_amount = None
    lines = [l.strip().lower() for l in table_text.strip().split("\n") if l.strip()]
    for l in lines:
        if l.startswith("|long-term debt"):
            long_term_debt_amount = extract_amount(l)
        elif l.startswith("|total"):
            total_amount = extract_amount(l)
    if long_term_debt_amount is None or total_amount is None:
        raise ValueError("Required rows not found in the table text")
    percentage = round(long_term_debt_amount / total_amount * 100)
    return percentage


SCENARIO_TABLE = """
|( dollars in millions ) contractual obligations|( dollars in millions ) total|( dollars in millions ) less than1 year|( dollars in millions ) 1 - 3years|( dollars in millions ) 3 - 5years|more than5 years|
|-|-|-|-|-|-|
|long-term debt|$ 261.0|$ 18.6|$ 181.2|$ 29.2|$ 32.0|
|fixed rate interest|22.4|6.1|9.0|5.1|2.2|
|operating leases|30.2|7.2|7.9|5.4|9.7|
|purchase obligations|45.5|45.5|-|-|-|
|total|$ 359.1|$ 77.4|$ 198.1|$ 39.7|$ 43.9|
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    pct = compute_percentage(SCENARIO_TABLE)
    answer = f"{pct}%"

    # ensure directory exists
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()