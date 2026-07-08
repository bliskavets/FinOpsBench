import argparse
import re

SCENARIO = """
asbestos claims the company and several of its us subsidiaries are defendants in asbestos cases .

----
Table:

||asbestos cases|
|-|-|
|as of december 31 2009|526|
|case adjustments|2|
|new cases filed|41|
|resolved cases|-70 ( 70 )|
|as of december 31 2010|499|
----

because many of these cases involve numerous plaintiffs , the company is subject to claims significantly in excess of the number of actual cases .
"""


def extract_case_count(text: str, year: int) -> int:
    """Extract the asbestos case count for a given year from the scenario text."""
    # Regex looks for the line starting with "as of december 31 YYYY" followed by a vertical bar and digits
    pattern = rf"as of december 31\s+{year}\s*\|\s*(-?\d+)"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Could not find asbestos cases for year {year} in the scenario text.")
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser(description="Compute percentage decline in asbestos cases from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    cases_2009 = extract_case_count(SCENARIO, 2009)
    cases_2010 = extract_case_count(SCENARIO, 2010)

    # Calculate percentage change (new - old) / old * 100, resulting in a negative number for decline
    pct_change = (cases_2010 - cases_2009) / cases_2009 * 100

    # Round to one decimal place as in the expected answer
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()