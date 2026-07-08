import re
import argparse
import textwrap

# ---------------------------------------------------------------------------
# Scenario snippet (ONLY the textual description – **not** the full table)
# ---------------------------------------------------------------------------
description = textwrap.dedent(
    """
    Dodd-Frank limits on interchange rates were effective October 1 , 2011 and had a negative impact on revenue of approximately $ 314 million in 2012 and $ 75 million in 2011 .
    """
)

# ---------------------------------------------------------------------------
# Helper: extract the two negative-impact numbers and map them to their years
# ---------------------------------------------------------------------------

def extract_negative_impacts(text: str):
    """Return a tuple (impact_2011, impact_2012) as *integers* (millions USD).

    The sentence structure we expect is roughly::
        "... negative impact on revenue of approximately $ 314 million in 2012 and $ 75 million in 2011"

    A robust way is therefore to search for every  "<number> million in <year>"  fragment
    and then pick out the numbers for 2011 and 2012.
    """
    # Remove commas and dollar signs to simplify pattern matching
    clean = re.sub(r"[,$]", "", text)

    # Pattern:  "<number> million in <year>"
    patt = re.compile(r"(\d+)\s+million\s+in\s+(2011|2012)", re.IGNORECASE)

    impacts = {}
    for amount, year in patt.findall(clean):
        impacts[year] = int(amount)

    if "2011" not in impacts or "2012" not in impacts:
        raise ValueError("Failed to locate both 2011 and 2012 impact values in text.")

    return impacts["2011"], impacts["2012"]


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    impact_2011, impact_2012 = extract_negative_impacts(description)
    total_impact = impact_2011 + impact_2012  # both already in *millions*

    # Persist the answer as a *string*
    with open(args.output, "w") as fh:
        fh.write(str(total_impact))


if __name__ == "__main__":
    main()
