import argparse
import re
import sys


def extract_dso_values(text: str):
    """Extract the 2015 and 2014 Days of Sales Outstanding (DSO) from the
    markdown‐style table embedded in *text*.

    Returns
    -------
    tuple[int, int]
        A 2-tuple containing the (dso_2015, dso_2014) integer values.
    """
    # We look for the table row that starts with "days of sales outstanding" and
    # capture the first two numeric cells that follow it.  Because the row may
    # contain parenthesis, extra spaces, etc., we opt for a permissive regex.
    #
    # Example row (markdown):
    # |days of sales outstanding ( dso ) ( 1 )|48|42|44|
    pattern = re.compile(
        r"days\s+of\s+sales\s+outstanding.*?\|\s*([-]?\d+)\s*\|\s*([-]?\d+)\s*\|",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the DSO row in the provided text.")

    dso_2015 = int(match.group(1))
    dso_2014 = int(match.group(2))
    return dso_2015, dso_2014


def calculate_percent_change(new_value: int, old_value: int) -> float:
    """Return the percentage change from *old_value* to *new_value*."""

    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when calculating percent change.")
    return (new_value - old_value) / old_value * 100.0


def main(output_path: str):
    # Full scenario text (trimmed to the table region relevant for extraction)
    scenario_text = """
|( in days )|december 31 , 2015|december 31 , 2014|december 31 , 2013|
|-|-|-|-|
|days of sales outstanding ( dso ) ( 1 )|48|42|44|
|days of supply in inventory ( dio ) ( 2 )|13|13|14|
|days of purchases outstanding ( dpo ) ( 3 )|-40 ( 40 )|-34 ( 34 )|-35 ( 35 )|
|cash conversion cycle|21|21|23|
"""

    # ------------------------------------------------------------------
    # 1️⃣  Extract numeric values
    # ------------------------------------------------------------------
    dso_2015, dso_2014 = extract_dso_values(scenario_text)

    # ------------------------------------------------------------------
    # 2️⃣  Compute percent change and round as required
    # ------------------------------------------------------------------
    percent_change = calculate_percent_change(dso_2015, dso_2014)
    percent_change_rounded = round(percent_change, 1)  # 1-decimal place → e.g., 14.3

    answer = f"{percent_change_rounded}%"

    # ------------------------------------------------------------------
    # 3️⃣  Persist answer
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percent change in DSO from 2014 to 2015.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as err:
        print(f"Error during execution: {err}", file=sys.stderr)
        sys.exit(1)