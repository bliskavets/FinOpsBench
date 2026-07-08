import argparse
import re


def clean_amount(amount_str):
    """Convert amount strings like "$ 150000" or "$ 250,000" to numeric int."""
    # Remove dollar sign, parentheses, commas, spaces
    cleaned = amount_str.replace("$", "").replace(",", "").strip()
    return int(re.findall(r"[-]?\d+", cleaned)[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Table data extracted from scenario (hard-coded for initial solution)
    table_rows = [
        {
            "description": "interest rate swap agreement",
            "notional_amount": "$ 150000",
            "interest_rate": "3.95% ( 3.95 % )",
            "term": "expiring in 2009",
            "carrying_fair": "$ -369 ( 369 )"
        },
        {
            "description": "interest rate swap agreement",
            "notional_amount": "100000",
            "interest_rate": "4.08% ( 4.08 % )",
            "term": "expiring in 2010",
            "carrying_fair": "-571 ( 571 )"
        },
        {
            "description": "total",
            "notional_amount": "$ 250000",
            "interest_rate": "",
            "term": "",
            "carrying_fair": "$ -940 ( 940 )"
        }
    ]

    # Identify 3.95% swap and total notional
    target_notional = None
    total_notional = None
    for row in table_rows:
        if "3.95%" in row["interest_rate"]:
            target_notional = clean_amount(row["notional_amount"])
        if row["description"].lower().strip() == "total":
            total_notional = clean_amount(row["notional_amount"])

    if target_notional is None or total_notional is None or total_notional == 0:
        raise ValueError("Necessary data not found in table.")

    percentage = (target_notional / total_notional) * 100
    # Format as integer percentage (no decimal if .0)
    if percentage.is_integer():
        answer = f"{int(percentage)}%"
    else:
        answer = f"{percentage:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()