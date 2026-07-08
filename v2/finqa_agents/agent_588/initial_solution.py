import re
import argparse

TABLE_STR = """
|foreign currency translation|$ 368.8|$ -49.4 ( 49.4 )|$ 319.4|
|foreign currency hedges|-45.4 ( 45.4 )|78.4|33.0|
|unrealized gain/ ( loss ) on securities|-1.9 ( 1.9 )|0.6|-1.3 ( 1.3 )|
|unrecognized prior service cost and unrecognized gain/ ( loss ) in actuarial assumptions|-31.2 ( 31.2 )|-79.9 ( 79.9 )|-111.1 ( 111.1 )|
|accumulated other comprehensive income|$ 290.3|$ -50.3 ( 50.3 )|$ 240.0|
"""


def extract_last_numeric(cell: str) -> float:
    """Extract the last numeric value (with optional sign and decimal) in the table cell."""
    numbers = re.findall(r"[-+]?[0-9]*\.?[0-9]+", cell.replace(",", ""))
    if not numbers:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(numbers[-1])


def parse_table(table_str: str):
    """Return a dict mapping the row header to the numeric value for 2008 balance column."""
    rows = {}
    for line in table_str.strip().splitlines():
        if not line.strip() or not line.startswith("|"):
            continue
        # Split by '|' but keep empty leading element, remove last empty due to trailing '|'
        parts = line.split("|")[1:-1]
        header = parts[0].strip().lower()
        balance_2008_cell = parts[-1]
        rows[header] = extract_last_numeric(balance_2008_cell)
    return rows


def compute_percentage_increase():
    rows = parse_table(TABLE_STR)

    actual_aoci = rows["accumulated other comprehensive income"]  # 240.0
    unrec_loss = rows[
        "unrecognized prior service cost and unrecognized gain/ ( loss ) in actuarial assumptions"
    ]  # -111.1

    # Remove the unrecognized losses/costs (they are negative, so subtracting them adds magnitude)
    hypothetical_aoci = actual_aoci - unrec_loss

    percent_higher = (hypothetical_aoci - actual_aoci) / actual_aoci * 100

    # Round to two decimal places in accordance with typical financial reporting
    return round(percent_higher, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage increase.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = compute_percentage_increase()

    # Write the answer as a string, e.g., "46.29%"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{answer}%")


if __name__ == "__main__":
    main()