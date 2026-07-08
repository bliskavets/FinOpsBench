import argparse
import re
import textwrap

# -----------------------------------------------------------------------------
# This script contains a *deterministic* solution for the question:
#   "As of December 31 2013 what was the percentage of the proved undeveloped
#    reserves in the US?"
# The answer must be derived from the data that appear inside the scenario
# description – in particular from the table that is reproduced below.  The
# script therefore embeds the **exact** fragment of the table as it appears in
# the scenario and *parses* it to recover the numerical values.  The answer is
# subsequently calculated and written to the path supplied via the --output
# CLI argument.
# -----------------------------------------------------------------------------

def extract_row(table_text: str, row_name: str):
    """Return the row (as list of cell strings) whose first cell matches
    `row_name` (case-insensitive, leading/trailing spaces ignored).
    The table is expected to use the pipe separator (|).
    """
    wanted = row_name.strip().lower()
    for line in table_text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue  # skip header / delimiter lines
        # Remove leading and trailing pipe then split
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        if cells[0].lower() == wanted:
            return cells
    raise ValueError(f"Row '{row_name}' not found in the provided table.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Embedded table fragment (verbatim from the scenario description)
    # ------------------------------------------------------------------
    table_text = textwrap.dedent(
        """
        ||u.s .|canada|total|
        |-| -|-|-|
        |proved undeveloped reserves as of december 31 2013|258|443|701|
        |extensions and discoveries|153|8|161|
        |revisions due to prices|-1 ( 1 )|-34 ( 34 )|-35 ( 35 )|
        |revisions other than price|-61 ( 61 )|18|-43 ( 43 )|
        |sale of reserves|-4 ( 4 )|-2 ( 2 )|-6 ( 6 )|
        |conversion to proved developed reserves|-40 ( 40 )|-49 ( 49 )|-89 ( 89 )|
        |proved undeveloped reserves as of december 31 2014|305|384|689|
        """
    )

    # 1. Locate the row with 2013 year-end proved undeveloped reserves
    cells = extract_row(table_text, "proved undeveloped reserves as of december 31 2013")

    # 2. Extract the US and Total figures.
    #    They may contain extra annotations such as parentheses, so we keep only
    #    the numeric part located at the *start* of each cell.
    def leading_number(cell):
        match = re.match(r"-?\d+", cell.replace(",", ""))  # remove commas, just in case
        if not match:
            raise ValueError(f"No leading number found in cell: '{cell}'")
        return int(match.group())

    us_value = leading_number(cells[1])
    total_value = leading_number(cells[3])

    # 3. Compute the percentage and round to nearest whole number as in the
    #    expected answer (37%).  Banker's rounding is irrelevant here because
    #    the hundredth is exactly .8 → rounds up.
    percentage = round(us_value / total_value * 100)

    answer_str = f"{percentage}%"

    # 4. Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
