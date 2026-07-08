import argparse
import re

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_grant_fair_values(table_text: str):
    """Return (value_2018, value_2017) as floats parsed from *table_text*.

    The function is deliberately written to be tolerant of leading whitespace
    and of whether or not each line in the Markdown-style table begins with a
    pipe ("|").  It simply walks through every line, finds the one that
    mentions "grant date fair value per share" (case-insensitive), then splits
    that line on pipes to grab the numeric values.
    """

    target_row = None
    for raw_line in table_text.splitlines():
        line = raw_line.strip()  # remove leading/trailing whitespace
        # We only care about data rows, so ignore header separator lines like "|-|-|-|-|"
        if "grant date fair value per share".lower() in line.lower():
            target_row = line
            break

    if target_row is None:
        raise ValueError("Could not find the grant-date fair-value row in the table.")

    # Ensure the row is pipe-delimited – if the author forgot the leading pipe,
    # add one temporarily so that split("|") works uniformly.
    if not target_row.startswith("|"):
        target_row = "|" + target_row
    if not target_row.endswith("|"):
        target_row = target_row + "|"

    parts = [p.strip() for p in target_row.strip("|").split("|")]
    # Expected layout: [row_name, 2018_value, 2017_value, 2016_value]
    if len(parts) < 3:
        raise ValueError("Unexpected table format – not enough columns.")

    def to_float(cell: str) -> float:
        """Extract the first numeric substring from *cell* and return it as float."""
        m = re.search(r"[\d,.]+", cell.replace(",", ""))
        if m is None:
            raise ValueError(f"No numeric value found in cell '{cell}'.")
        return float(m.group(0))

    value_2018 = to_float(parts[1])
    value_2017 = to_float(parts[2])
    return value_2018, value_2017


def compute_percentage_increase(new: float, old: float) -> float:
    """Return the percentage increase from *old* to *new*."""
    return (new - old) / old * 100.0


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> str:
    # NOTE: In the real benchmark environment, the agent will *not* receive the
    # table.  For this *initial solution* script, however, we embed the table
    # verbatim so that we can compute the gold answer deterministically.
    scenario_table = """
    ||2018|2017|2016|
    |-|-|-|-|
    |expected volatility|17.23% ( 17.23 % )|17.40% ( 17.40 % )|15.90% ( 15.90 % )|
    |risk-free interest rate|2.36% ( 2.36 % )|1.53% ( 1.53 % )|0.91% ( 0.91 % )|
    |expected life ( years )|3.0|3.0|3.0|
    |grant date fair value per share|$ 73.62|$ 72.81|$ 77.16|
    """

    val_2018, val_2017 = extract_grant_fair_values(scenario_table)
    pct_increase = compute_percentage_increase(val_2018, val_2017)

    # Round to one decimal place to match the expected answer format
    answer = f"{round(pct_increase, 1)}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer_str = main()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)
