import argparse
import re
import textwrap


def parse_operating_profit(table_text: str):
    """Extract 2014 and 2013 operating profit from a markdown table string.

    Args:
        table_text: Raw markdown table.
    Returns:
        Tuple (profit_2014, profit_2013) as floats.
    """
    # Allow any leading whitespace before the first pipe
    pattern = re.compile(r"^\s*\|\s*operating profit\s*\|([^\n]+)$", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError("Operating profit row not found in table text")

    # Split captured group by pipe symbol and clean whitespace
    cells = [c.strip() for c in match.group(1).split('|')]
    if len(cells) < 2:
        raise ValueError("Expected at least two year columns for operating profit")

    def to_float(cell: str) -> float:
        # Remove $ , spaces and any non-numeric/period/minus characters
        cleaned = re.sub(r"[^0-9.+-]", "", cell)
        if cleaned == "":
            raise ValueError(f"Unable to parse numeric value from cell '{cell}'")
        return float(cleaned)

    profit_2014 = to_float(cells[0])
    profit_2013 = to_float(cells[1])
    return profit_2014, profit_2013


def compute_growth_rate(new: float, old: float) -> float:
    if old == 0:
        raise ZeroDivisionError("Previous year value is zero, cannot compute growth rate")
    return (new - old) / old * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute 2014 operating-profit growth rate for Aeronautics vs 2013")
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    # Raw markdown table extracted from scenario (indentation removed with dedent)
    scenario_table = textwrap.dedent("""
        ||2014|2013|2012|
        |-|-|-|-|
        |net sales|$ 14920|$ 14123|$ 14953|
        |operating profit|1649|1612|1699|
        |operating margins|11.1% ( 11.1 % )|11.4% ( 11.4 % )|11.4% ( 11.4 % )|
        |backlog at year-end|$ 27600|$ 28000|$ 30100|
    """)

    p2014, p2013 = parse_operating_profit(scenario_table)
    growth = compute_growth_rate(p2014, p2013)
    answer = format_percentage(growth, 1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also print to stdout for convenience when running locally
    print(answer)


if __name__ == "__main__":
    main()
