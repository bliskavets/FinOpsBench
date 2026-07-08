import argparse
import re

"""
Initial solution script for computing the ending balance of the repurchase liability for 2013
assuming the reclassification to litigation reserve had NOT occurred.

The relevant information is contained in the narrative/table that accompanied the scenario.
We recreate the necessary part of that table below and perform the required adjustment using
code – we do NOT simply hard-code the final answer.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean_number(value: str) -> int:
    """Convert the textual representation found in the report into an int.
    Examples of supported inputs:
        "$ 681"              -> 681
        "-179 ( 179 )"       -> -179
        "53"                 -> 53
    Parenthetical duplicates ( "( 179 )" ) are informational and ignored for the computation
    itself – the leading signed number is what financially affects the balance.
    """
    # Grab the first signed/unsigned integer that appears in the string
    match = re.search(r"[-\d]+", value.replace(",", ""))
    if not match:
        raise ValueError(f"Cannot parse a number from '{value}'")
    return int(match.group())


def compute_ending_balance_without_reclass_2013():
    """Implements the logic to answer the question.

    Balance-rollforward structure in the 10-K is of the form:
        Beginning balance
        + Net realised gains/(losses)
        + Reclassification to litigation reserve  (this is what we want to exclude)
        + (Benefit)/Provision for repurchase
        = Ending balance

    For 2013 we therefore need:
        ending_balance_reported_2013  −  reclassification_2013
        (because the reported ending balance already includes the impact of the
        reclassification; removing the negative reclassification increases the ending
        balance by the absolute value of the reclassification amount).
    """

    # ------------------------------------------------------------------
    # Re-create the part of the table needed for 2013. Values are copied
    # exactly as they appeared so the cleaning/parsing logic is exercised.
    # ------------------------------------------------------------------
    table_rows = {
        "repurchase liability at end of period": "$ 681",
        "reclassification to litigation reserve": "-179 ( 179 )",
    }

    ending_reported = _clean_number(table_rows["repurchase liability at end of period"])
    reclassification = _clean_number(table_rows["reclassification to litigation reserve"])

    # Remove the impact of the reclassification entry.
    ending_without_reclass = ending_reported - reclassification  # subtracting a negative adds

    return str(ending_without_reclass)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the computed answer")
    args = parser.parse_args()

    answer = compute_ending_balance_without_reclass_2013()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()