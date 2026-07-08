import re
import argparse
import textwrap

# Scenario description as provided
SCENARIO_TEXT = textwrap.dedent("""
On november 18 , 2014 , the company entered into a collateralized reinsurance agreement with kilimanjaro to provide the company with catastrophe reinsurance coverage .
this agreement is a multi-year reinsurance contract which covers specified earthquake events .
... (text truncated for brevity in code, full paragraph not strictly required for computation) ...
kilimanjaro has financed the various property catastrophe reinsurance coverages by issuing catastrophe bonds to unrelated , external investors .
on april 24 , 2014 , kilimanjaro issued $ 450000 thousand of notes ( 201cseries 2014-1 notes 201d ) .
on november 18 , 2014 , kilimanjaro issued $ 500000 thousand of notes ( 201cseries 2014-2 notes 201d ) .
on december 1 , 2015 , kilimanjaro issued $ 625000 thousand of notes ( 201cseries 2015-1 notes ) .
on april 13 , 2017 , kilimanjaro issued $ 950000 thousand of notes ( 201cseries 2017-1 notes ) and $ 300000 thousand of notes ( 201cseries 2017-2 notes ) .
""")


def extract_notes_total(text: str, start_year: int = 2014, end_year: int = 2017) -> int:
    """Extract the total value (in thousands) of notes issued by Kilimanjaro between start_year and end_year inclusive."""
    # Regex will capture the year and all monetary amounts expressed as "xxxxx thousand"
    # Handles sentences where multiple amounts can appear (as in 2017 line)
    pattern = re.compile(r"on\s+[a-z]+\s+\d{1,2}\s*,\s*(\d{4})\s*,\s*kilimanjaro issued(.*?)\.", re.IGNORECASE | re.DOTALL)
    money_regex = re.compile(r"\$\s*([\d,]+)\s*thousand", re.IGNORECASE)

    total = 0
    for match in pattern.finditer(text):
        year = int(match.group(1))
        if start_year <= year <= end_year:
            rest_of_sentence = match.group(2)
            for money_match in money_regex.finditer(rest_of_sentence):
                amount_str = money_match.group(1).replace(",", "")
                total += int(amount_str)
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute total notes issued by Kilimanjaro (in thousands).")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    total_thousands = extract_notes_total(SCENARIO_TEXT)

    # Write the answer as a string exactly matching expected format
    with open(args.output, "w") as f:
        f.write(str(total_thousands))


if __name__ == "__main__":
    main()
