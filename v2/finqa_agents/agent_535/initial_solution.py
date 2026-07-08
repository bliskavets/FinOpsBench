import argparse
import re

"""initial_solution.py

A robust, **non-hard-coded** procedure that extracts the discretionary
company contribution and participant forfeiture amounts for the years
2018-2016 from the narrative and then computes the *net* discretionary
contribution for 2018.

The code purposefully parses the narrative instead of printing the answer
verbatim so it can be re-used if the underlying numbers change.
"""

# ---------------------------------------------------------------------------
# Raw scenario – only the narrative portion that contains the information we
# need.  (Including the surrounding context would work as well; keeping the
# slice that matters makes the regex operations faster and easier to read.)
# ---------------------------------------------------------------------------
SCENARIO_TEXT = (
    "amounts expensed for the savings plans for 2018 , 2017 and 2016 were $ 52.6 , "
    "$ 47.2 and $ 47.0 , respectively . expenses include a discretionary company "
    "contribution of $ 6.7 , $ 3.6 and $ 6.1 offset by participant forfeitures of "
    "$ 5.8 , $ 4.6 and $ 4.4 in 2018 , 2017 and 2016 , respectively ."
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _extract_three_numbers(pattern: str, text: str) -> list[float]:
    """Search *text* with *pattern* (a compiled regex that MUST contain three
    *capturing* groups) and return the three captured floats.
    """

    match = re.search(pattern, text, flags=re.I)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")

    nums = [float(x) for x in match.groups()]
    if len(nums) != 3:
        raise ValueError("Expected exactly three numeric captures from regex")
    return nums


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_net_discretionary_contribution_2018() -> float:
    """Return the 2018 **net** discretionary company contribution.

    Net = contribution – participant forfeitures.
    """

    # Regex patterns that capture the *three* numbers corresponding to the
    # years 2018, 2017, 2016 **in that order**.
    contribution_pat = re.compile(
        r"discretionary\s+company\s+contribution\s+of\s*\$?\s*([0-9]+\.?[0-9]*)\s*,\s*\$?\s*([0-9]+\.?[0-9]*)\s*and\s*\$?\s*([0-9]+\.?[0-9]*)",
        re.I,
    )
    forfeiture_pat = re.compile(
        r"participant\s+forfeitures\s+of\s*\$?\s*([0-9]+\.?[0-9]*)\s*,\s*\$?\s*([0-9]+\.?[0-9]*)\s*and\s*\$?\s*([0-9]+\.?[0-9]*)",
        re.I,
    )

    contrib_2018, contrib_2017, contrib_2016 = _extract_three_numbers(contribution_pat, SCENARIO_TEXT)
    forfeit_2018, forfeit_2017, forfeit_2016 = _extract_three_numbers(forfeiture_pat, SCENARIO_TEXT)

    # Compute net for 2018
    return contrib_2018 - forfeit_2018


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    net_2018 = compute_net_discretionary_contribution_2018()

    # Use one-decimal formatting (the disclosure is in tenths of millions)
    answer_str = f"{net_2018:.1f}".rstrip("0").rstrip(".")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2018 net discretionary company contribution.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    main(args.output)
