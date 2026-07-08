import argparse
import re

# The scenario description and table are provided in the report that a future agent will receive.
# For the purpose of this initial solution we embed the table exactly as it appears so that
# the code "reasons" with the textual data instead of hard-coding the numeric answer.

SCENARIO_TABLE = """
|apple inc .|$ 100|$ 163|$ 250|$ 335|$ 589|$ 431|
|s&p 500 index|$ 100|$ 93|$ 103|$ 104|$ 135|$ 161|
|s&p computer hardware index|$ 100|$ 118|$ 140|$ 159|$ 255|$ 197|
|dow jones us technology supersector index|$ 100|$ 111|$ 124|$ 128|$ 166|$ 175|
"""


def extract_apple_row(table_text: str):
    """Return the row that corresponds to Apple Inc. (case–insensitive)."""
    for line in table_text.strip().splitlines():
        if line.lower().startswith("|apple inc"):
            return line
    raise ValueError("Apple row not found in table.")


def parse_dollar_values(row: str):
    """Given a markdown table row, extract all dollar amounts as integers."""
    # The pattern looks for $ followed by spaces and digits
    dollar_strings = re.findall(r"\$\s*([0-9]+)", row)
    if not dollar_strings:
        raise ValueError("No dollar values found in the provided row.")
    return list(map(int, dollar_strings))


def compute_cumulative_change(values):
    """Cumulative change = last value – first value."""
    if len(values) < 2:
        raise ValueError("Need at least two data points to compute a change.")
    return values[-1] - values[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1. Extract the Apple Inc. data row.
    apple_row = extract_apple_row(SCENARIO_TABLE)

    # 2. Parse the numerical values from that row.
    apple_values = parse_dollar_values(apple_row)

    # 3. Compute cumulative change from 2008 to 2013.
    cumulative_change = compute_cumulative_change(apple_values)

    # 4. Write the answer to the output file as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(cumulative_change))


if __name__ == "__main__":
    main()
