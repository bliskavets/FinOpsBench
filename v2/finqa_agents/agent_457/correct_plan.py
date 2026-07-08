import argparse
from tools import (
    get_goodwill_millions,
    get_fair_value_percent,
    multiply_numbers,
)


REPORTING_UNIT_NAME = "emea regional consumer banking"


def main():
    """Execute the deterministic (non-agentic) solution path.

    The logic mirrors how a future agent *should* solve the problem by
    orchestrating the available tools:

    1. Obtain the goodwill (in millions of dollars) for the target reporting
       unit.
    2. Obtain the fair-value-to-book percentage for the same unit.
    3. Multiply those two figures to reconstruct the fair-value amount
       (still expressed in millions of dollars).
    4. Persist the resulting integer as plain text in the file path provided
       via the ``--output`` CLI argument.
    """

    parser = argparse.ArgumentParser(description="Compute fair value for a reporting unit using provided tools.")
    parser.add_argument(
        "--output", required=True, help="Path to the file that will contain the answer as plain text."
    )
    args = parser.parse_args()

    # Step 1 – pull data via abstraction tools (no raw SQL here)
    goodwill_mln = get_goodwill_millions(REPORTING_UNIT_NAME)
    percent = get_fair_value_percent(REPORTING_UNIT_NAME)

    # Step 2 – perform the arithmetic using the exposed helper tool
    fair_value_mln = multiply_numbers(goodwill_mln, percent)

    # Step 3 – save answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(fair_value_mln))


if __name__ == "__main__":
    main()
