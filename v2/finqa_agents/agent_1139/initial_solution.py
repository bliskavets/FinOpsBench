import argparse
import re

TABLE = """
|in millions|fair value impact may 27 2018|fair value impact averageduringfiscal 2018|fair value impact may 282017|
|-|-|-|-|
|interest rate instruments|$ 33.2|$ 27.5|$ 25.1|
|foreign currency instruments|21.3|23.1|24.6|
|commodity instruments|1.9|2.1|3.2|
|equity instruments|2.0|1.4|1.3|
"""


def _extract_number(cell: str) -> float:
    """Clean the cell content and convert it to a float."""
    # Remove dollar signs, commas, and any other non-number characters except dot and minus
    cleaned = re.sub(r"[^0-9.\-]", "", cell)
    return float(cleaned) if cleaned else 0.0


def compute_net_change(table_md: str) -> float:
    """Compute the net change of interest rate instruments from 2017 to 2018."""
    for line in table_md.splitlines():
        # we expect the row to start with a pipe followed by the row name
        if line.lower().startswith("|interest rate instruments"):
            # Split by pipe and remove empty strings from edges
            parts = [p.strip() for p in line.strip().split("|") if p.strip()]
            if len(parts) < 4:
                raise ValueError("Unexpected table format for interest rate instruments row")
            value_2018 = _extract_number(parts[1])  # 2018 value
            value_2017 = _extract_number(parts[3])  # 2017 value
            return round(value_2018 - value_2017, 1)  # one decimal place as in the sample
    raise ValueError("Interest rate instruments row not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    net_change = compute_net_change(TABLE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
