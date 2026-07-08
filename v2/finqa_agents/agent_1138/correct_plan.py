import argparse

"""correct_plan.py
---------------------------------------------------------------------
Derives the answer to the question:
    "In 2013, WITHOUT the reclassification to litigation reserve, what
     would the ending balance of repurchase liability be (in millions)?"

The script MUST obtain all numeric facts by calling the approved tools
in tools.py; it cannot hard-code table values.  The logic implemented
is intentionally simple and transparent so that the path taken by an
agent later on is reproducible.

Accounting logic
----------------
For a roll-forward schedule, the reported ending balance for a year
already incorporates every line item that precedes it—including any
"reclassification to litigation reserve" entry.  If we wish to know the
hypothetical ending balance *excluding* that reclassification, we need
only reverse its impact:

    adjusted_ending = reported_ending - reclassification_amount

The sign convention in the database is that amounts are stored exactly
as displayed in the report (i.e. a negative value for a credit that
reduced the liability).  Therefore subtracting the (negative) amount is
the same as *adding back* its absolute value.
"""

from tools import (
    get_repurchase_liability_end,
    get_reclassification_to_litigation_reserve,
)

# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_adjusted_ending_balance(year: int = 2013) -> int:
    """Return the ending balance in millions *excluding* the reclassification."""

    reported_end = get_repurchase_liability_end(year)
    reclass_amount = get_reclassification_to_litigation_reserve(year)

    # Remove the impact of the reclassification entry.
    adjusted_end = reported_end - reclass_amount
    return adjusted_end


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be saved"
    )
    args = parser.parse_args()

    answer_int = compute_adjusted_ending_balance()
    answer_str = str(answer_int)  # must be a string per environment spec

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
