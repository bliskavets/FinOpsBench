import argparse
import re

SCENARIO = """
masco corporation notes to consolidated financial statements ( continued ) t .
other commitments and contingencies litigation .
... (scenario truncated for brevity in parsing example) ...
changes in the company 2019s warranty liability were as follows , in millions: .

----
Table:

||2012|2011|
|-|-|-|
|balance at january 1|$ 102|$ 107|
|accruals for warranties issued during the year|42|28|
|accruals related to pre-existing warranties|16|8|
|settlements made ( in cash or kind ) during the year|-38 ( 38 )|-38 ( 38 )|
|other net ( including currency translation )|-4 ( 4 )|-3 ( 3 )|
|balance at december 31|$ 118|$ 102|
----
"""

def extract_numbers_from_row(text: str, row_title: str):
    """Locate the markdown-like table row whose first column matches
    `row_title` (case–insensitive) and return the numeric cells that follow it
    as a list of floats.
    """
    # Make search case-insensitive by lowering everything once.
    lowered_text = text.lower()
    lowered_row_title = row_title.lower()

    # Regex:   |<row_title>|<rest_of_line_until_newline>
    pattern = re.compile(rf"\|{re.escape(lowered_row_title)}\|([^\n]+)")
    match = pattern.search(lowered_text)
    if not match:
        raise ValueError(f"Row titled '{row_title}' not found in the scenario text.")

    # The captured group contains the remainder of the row (everything after
    # the row title, up to the newline).  Split on the pipe to get individual
    # cell strings.
    row_cells = match.group(1).split("|")

    numbers = []
    for cell in row_cells:
        cell = cell.strip()
        if not cell:  # skip empty cells that stem from trailing '|'
            continue
        # Remove dollar signs, commas and parentheses used for the table’s
        # in-kind explanatory numbers.  Only the very first token (before any
        # whitespace) represents the value we need (e.g., "-38 ( 38 )" → "-38").
        token = cell.replace("$", "").split()[0]
        token = re.sub(r"[(),]", "", token)
        try:
            numbers.append(float(token))
        except ValueError:
            # If the cleaned token is still not a number we just ignore it.
            continue

    if len(numbers) < 2:
        raise ValueError("Could not extract two numeric values from the specified row.")
    return numbers  # expects [2012_value, 2011_value]

def compute_percent_change(new: float, old: float) -> str:
    """Return the percent change from `old` to `new` formatted as a string
    with a trailing percent symbol (e.g., "50%" or "12.5%")."""
    change_pct = (new - old) / old * 100
    # If the percent is an integer (within floating-point tolerance) format as
    # an int; otherwise keep one decimal place.
    if abs(change_pct - round(change_pct)) < 1e-9:
        return f"{int(round(change_pct))}%"
    return f"{round(change_pct, 1)}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percent change in accruals for warranties issued from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    row_title = "accruals for warranties issued during the year"
    value_2012, value_2011 = extract_numbers_from_row(SCENARIO, row_title)

    answer = compute_percent_change(value_2012, value_2011)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()