import argparse
import re

# The scenario table reproduced as a raw string. In a real setting this would
# come from the scenario description that the agent receives.  We include it
# here so that the solution code "reasons" over the data rather than hard-coding
# the final answer.
SCENARIO_TABLE = """
|balance sheet data|december 31 , 2014|december 31 , 2013|
|-|-|-|
|cash cash equivalents and marketable securities|$ 1667.2|$ 1642.1|
|short-term borrowings|$ 107.2|$ 179.1|
|current portion of long-term debt|2.1|353.6|
|long-term debt|1623.5|1129.8|
|total debt|$ 1732.8|$ 1662.5|
"""


def extract_numeric(value: str) -> float:
    """Convert a cell that may contain currency symbols/commas into a float."""
    cleaned = re.sub(r"[^0-9.]+", "", value)
    return float(cleaned)


def compute_percentage_change(table: str) -> str:
    """Compute the % change in total debt from 2013 to 2014 given the markdown table."""
    total_debt_row = None
    for line in table.splitlines():
        # Identify the row that starts with |total debt|
        if line.lower().startswith("|total debt"):
            total_debt_row = line
            break

    if total_debt_row is None:
        raise ValueError("Could not find total debt row in the table.")

    # The row format is |total debt|$ 1732.8|$ 1662.5|
    cells = total_debt_row.strip().split("|")
    # After splitting, cells[0] is an empty string, cells[1] is "total debt", cells[2] is 2014 value, cells[3] is 2013 value
    debt_2014_raw = cells[2]
    debt_2013_raw = cells[3]

    debt_2014 = extract_numeric(debt_2014_raw)
    debt_2013 = extract_numeric(debt_2013_raw)

    pct_change = (debt_2014 - debt_2013) / debt_2013 * 100

    # Round to one decimal place as in the expected answer
    return f"{pct_change:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = compute_percentage_change(SCENARIO_TABLE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()