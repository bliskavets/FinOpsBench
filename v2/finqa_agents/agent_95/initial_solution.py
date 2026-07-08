import argparse
import re
import sys

"""
Initial solution to compute the total of percentage rents for fiscal years 2002
and 2001.

The narrative sentence is (spacing/new-line differences possible):
    "these percentage rents approximated $ 3662000 , $ 1832000 , and
     $ 2157000 , for the years ended december 31 , 2003 , 2002 , and 2001 ."

The order of the amounts is 2003, 2002, 2001.  We therefore need the second
and the third amounts (1832000 and 2157000) and add them together.

The previous implementation failed because the regular expression did not allow
for the literal word "and" that appears between the second and third amounts
(", and $ 2157000").  The pattern below is updated to handle an optional
"and" (with arbitrary surrounding whitespace/new-lines).
"""

def extract_total_percentage_rents(text: str) -> str:
    """Return the sum (as *string*) of the 2002 and 2001 percentage rents.

    Args:
        text: Scenario narrative.
    Returns:
        Sum of the dollar amounts (in thousands) for 2002 and 2001 expressed
        as a *string* so that it can be directly written to the output file.
    Raises:
        ValueError: If the three required amounts cannot be located.
    """

    # Regex that tolerates arbitrary whitespace/new-lines and an optional "and"
    pattern = re.compile(
        r"percentage\s+rents\s+approximated\s+\$\s*([\d,]+)\s*,\s*\$?\s*([\d,]+)\s*,?\s*(?:and\s*)?\$?\s*([\d,]+)",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate percentage rents figures in the text.")

    amt_2003, amt_2002, amt_2001 = match.groups()

    # Remove thousands separators (if any) and convert to int
    amt_2002_int = int(amt_2002.replace(",", ""))
    amt_2001_int = int(amt_2001.replace(",", ""))

    total = amt_2002_int + amt_2001_int
    return str(total)


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Compute total percentage rents for 2002 and 2001.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Scenario excerpt required for the computation (the agent will get this in full)
    scenario_text = """
    vornado realty trust 77 cash flows the company expects to contribute $ 959000 to the plans in 2004 .
    leases as lessor : the company leases space to tenants under operating leases .
    these amounts do not include rentals based on tenants 2019 sales .
    these percentage rents approximated $ 3662000 , $ 1832000 , and $ 2157000 , for the years ended december 31 , 2003 , 2002 , and 2001 .
    """

    answer = extract_total_percentage_rents(scenario_text)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()