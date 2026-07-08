import argparse
import re
import textwrap

# Scenario description provided as a literal string (it would normally come from a file or another source)
SCENARIO_DESCRIPTION = textwrap.dedent(
    """
    notes to consolidated financial statements ( continued ) note 8 2014commitments and contingencies ( continued ) provide renewal options for terms of 3 to 7 additional years .
    leases for retail space are for terms of 5 to 20 years , the majority of which are for 10 years , and often contain multi-year renewal options .
    as of september 29 , 2007 , the company 2019s total future minimum lease payments under noncancelable operating leases were $ 1.4 billion , of which $ 1.1 billion related to leases for retail space .
    rent expense under all operating leases , including both cancelable and noncancelable leases , was $ 151 million , $ 138 million , and $ 140 million in 2007 , 2006 , and 2005 , respectively .
    future minimum lease payments under noncancelable operating leases having remaining terms in excess of one year as of september 29 , 2007 , are as follows ( in millions ) : fiscal years .
    """
)


def extract_lease_term_range(text: str) -> int:
    """Extract the shortest and longest lease terms from the sentence
    'leases for retail space are for terms of X to Y years' and return their difference."""
    # Using a regex that captures the two numbers around the phrase "terms of ... to ... years"
    match = re.search(r"terms of\s+(\d+)\s+to\s+(\d+)\s+years", text)
    if not match:
        raise ValueError("Could not find lease term information in the provided text.")

    shortest = int(match.group(1))
    longest = int(match.group(2))
    return longest - shortest


def main():
    parser = argparse.ArgumentParser(description="Compute range between shortest and longest retail lease terms.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    range_years = extract_lease_term_range(SCENARIO_DESCRIPTION)

    # Write the answer as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(range_years))


if __name__ == "__main__":
    main()
