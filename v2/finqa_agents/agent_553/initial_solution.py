import argparse
import re

TABLE_STR = """
|calendar year:|pre-tax catastrophe losses|
|-|-|
|( dollars in millions )||
|2014|$ 62.2|
|2013|195.0|
|2012|410.0|
|2011|1300.4|
|2010|571.1|
"""


def parse_losses(table_str: str):
    """Parse the markdown table and return a dict {year: loss_float}."""
    losses = {}
    # Split into lines and iterate over those that look like rows with two pipes (year and loss)
    for line in table_str.strip().splitlines():
        line = line.strip()
        # Only care about lines that start with a pipe and contain two pipe separators
        if re.match(r"^\|\s*\d{4}\s*\|", line):
            # Remove leading and trailing pipe then split
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 2:
                continue
            year_str, loss_str = cells[0], cells[1]
            # Clean the loss value: remove $ , commas and spaces
            loss_clean = re.sub(r"[^0-9.]+", "", loss_str)
            try:
                losses[int(year_str)] = float(loss_clean)
            except ValueError:
                continue
    return losses


def compute_ratio(losses, numer_year, denom_year, precision=2):
    """Return the rounded ratio of losses[numer_year]/losses[denom_year]"""
    if numer_year not in losses or denom_year not in losses:
        raise ValueError("Required years not found in losses table")
    ratio = losses[numer_year] / losses[denom_year]
    return round(ratio, precision)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    losses = parse_losses(TABLE_STR)
    ratio = compute_ratio(losses, 2014, 2013)

    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
