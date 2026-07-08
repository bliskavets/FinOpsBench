import argparse
import re

"""Initial deterministic solution for the question
    "as of december 31 2017 what was percent of the net cash used for investing
    activities to the net cash provided by operating activities".

    Strategy
    1. Hard-code the scenario fragment that contains the markdown table (this
       is acceptable for the *initial_solution* artefact – the agent will NOT
       receive this table later on).
    2. Parse the markdown table to extract the 2017 figures for
       a) Net cash provided by operating activities
       b) Net cash used for investing activities
    3. Compute |investing| / operating and express it as a percentage with
       one-decimal-place precision.
    4. Write the answer to the path given by --output.
"""

###############################################################################
# Helpers
###############################################################################

def _clean_numeric(cell: str) -> float:
    """Convert a table cell such as "$ -15762 ( 15762 )" to a *float*.

    Rules:
        • Anything inside parentheses is ignored – companies often show the
          absolute number there. We only need the first signed figure.
        • Remove dollar signs, commas and stray spaces.
    """
    # Keep only the very first signed / unsigned number in the string
    cell = cell.replace("$", "").replace(",", "").strip()
    match = re.search(r"(-?\d+\.?\d*)", cell)
    if not match:
        raise ValueError(f"Cannot parse numeric value from cell: '{cell}'")
    return float(match.group(1))


def _extract_row_values(table_lines, row_prefix):
    """Return the *list* of numeric values for the row whose label starts with
    `row_prefix` (case-insensitive).
    """
    for raw_line in table_lines:
        line = raw_line.strip()
        if line.lower().startswith(row_prefix.lower()):
            parts = [p.strip() for p in line.split("|")[1:-1]]  # drop empties
            # first element is the row label; the rest are year columns
            return [_clean_numeric(cell) for cell in parts[1:]]
    raise RuntimeError(f"Row starting with '{row_prefix}' not found")

###############################################################################
# Main routine
###############################################################################

def main(output_path: str) -> None:
    # ---------------------------------------------------------------------
    # Scenario fragment (contains the markdown table) – **only used here**
    # ---------------------------------------------------------------------
    scenario_text = """
    in summary , our cash flows for each period were as follows : years ended ( in millions ) dec 30 , dec 31 , dec 26 .

    ----
    Table:

    |years ended ( in millions )|dec 302017|dec 312016|dec 262015|
    |-|-|-|-|
    |net cash provided by operating activities|$ 22110|$ 21808|$ 19018|
    |net cash used for investing activities|-15762 ( 15762 )|-25817 ( 25817 )|-8183 ( 8183 )|
    |net cash provided by ( used for ) financing activities|-8475 ( 8475 )|-5739 ( 5739 )|1912|
    |net increase ( decrease ) in cash and cash equivalents|$ -2127 ( 2127 )|$ -9748 ( 9748 )|$ 12747|
    ----
    """

    # ------------------------------------------------------------------
    # 1️⃣ Isolate the markdown-table section
    # ------------------------------------------------------------------
    lines = [ln for ln in scenario_text.splitlines() if ln.strip()]
    table_started = False
    table_lines = []
    for ln in lines:
        if ln.strip().startswith("|years ended"):
            table_started = True
        if table_started:
            # stop when we hit the closing delimiter line of dashes
            if ln.strip() == "----":
                break
            table_lines.append(ln)

    if not table_lines:
        raise RuntimeError("Failed to capture table lines from scenario text")

    # ------------------------------------------------------------------
    # 2️⃣ Extract numeric values
    # ------------------------------------------------------------------
    op_values = _extract_row_values(table_lines, "|net cash provided by operating activities")
    inv_values = _extract_row_values(table_lines, "|net cash used for investing activities")

    # Column order is: 2017, 2016, 2015
    operating_2017 = op_values[0]
    investing_2017 = inv_values[0]  # this is negative per convention

    # ------------------------------------------------------------------
    # 3️⃣ Compute percentage (absolute of investing divided by operating)
    # ------------------------------------------------------------------
    percentage = abs(investing_2017) / operating_2017 * 100
    answer = f"{percentage:.1f}%"

    # ------------------------------------------------------------------
    # 4️⃣ Persist result
    # ------------------------------------------------------------------
    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract & compute percentage from cash-flow table")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()
    main(args.output)
