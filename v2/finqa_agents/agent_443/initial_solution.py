import argparse
import re

# -----------------------------------------------------------------------------
# Hard-coded *scenario description* that includes the markdown table surrounded
# by "----" delimiters (exactly as it appears in the prompt).  In a real setting
# this would be read from a file or passed as an argument, but for the purposes
# of the *initial* reference solution we embed it directly so we can parse it.
# -----------------------------------------------------------------------------
SCENARIO_WITH_TABLE = """
edwards lifesciences corporation notes to consolidated financial statements ( continued ) 2 .
summary of significant accounting policies ( continued ) in may 2014 , the fasb issued an update to the accounting guidance on revenue recognition .
...
----
Table:

|past damages|$ 754.3|
|-|-|
|license agreement|238.0|
|covenant not to sue|77.7|
|total|$ 1070.0|
----
."""

# -----------------------------------------------------------------------------
# Helper to pull the first *numeric* token (digits & decimal point) from a line.
# It removes everything that is **not** a digit or a dot and converts the result
# to `float`.  This allows us to handle strings such as "$ 754.3" or "238.0".
# -----------------------------------------------------------------------------

def extract_numeric_value(markdown_row: str) -> float:
    cleaned = re.sub(r"[^0-9.]", "", markdown_row)
    if cleaned == "":
        raise ValueError(f"Could not find numeric value in row: {markdown_row}")
    return float(cleaned)


# -----------------------------------------------------------------------------
# Main routine: locate the markdown table, identify the *license agreement* and
# *total* rows, compute the percentage and persist the answer.
# -----------------------------------------------------------------------------

def compute_percentage_from_table() -> str:
    # 1️⃣  Grab the text sandwiched between the two "----" delimiters.
    segments = SCENARIO_WITH_TABLE.split("----")
    if len(segments) < 3:
        raise ValueError("Expected at least two '----' delimiters surrounding the table.")

    # After the split: index 0 -> text before first delimiter, index 1 -> table,
    # index 2 -> text after second delimiter.  We want the table segment.
    table_text = segments[1]

    # 2️⃣  Iterate over each markdown row and capture the needed figures.
    license_amount = None
    total_amount = None

    for line in table_text.splitlines():
        line_lower = line.lower()
        if "|license agreement" in line_lower:
            license_amount = extract_numeric_value(line)
        elif "|total" in line_lower:
            total_amount = extract_numeric_value(line)

    if license_amount is None or total_amount is None:
        raise ValueError("Failed to locate either the 'license agreement' or 'total' row in the table.")

    percentage = round((license_amount / total_amount) * 100)  # round to nearest whole number
    return f"{percentage}%"


def main(output_path: str):
    answer = compute_percentage_from_table()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()
    main(args.output)