import argparse

# Import the richer tool-set that operates on the *augmented* DB.
from tools_augmented import (
    list_company_obligations,
    calculate_percentage_of_category,
)


###############################################################################
# correct_plan_augmented.py                                                    #
# --------------------------------------------------------------------------- #
# This file contains the *reference* solution that navigates the more complex #
# augmented database (and associated tool set) to arrive at the final answer  #
# of **76%**.  No hidden shortcuts: we follow a short but multi-hop path that  #
# demonstrates the intended use of the public tools.                          #
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # Problem constants (derived from the question text)
    # -----------------------------------------------------------------------
    company = "International Paper"
    year = 2009
    target_category = "maturities of long-term debt"

    # -----------------------------------------------------------------------
    # Step 1 – Inspect what obligation categories exist for the company/year
    # (purely demonstrative – we could skip this, but it shows an extra hop)
    # -----------------------------------------------------------------------
    obligations_map = list_company_obligations(company, year, core_only=True)

    if target_category not in obligations_map:
        # Should never happen given our synthetic DB, but guard for completeness.
        raise RuntimeError(f"Expected category '{target_category}' missing for {company} {year}.")

    # -----------------------------------------------------------------------
    # Step 2 – Compute the percentage share of the target category
    # -----------------------------------------------------------------------
    pct = calculate_percentage_of_category(company, year, target_category)

    # Business convention in the 10-K: round to the nearest whole percent.
    pct_rounded = round(pct)
    answer = f"{pct_rounded}%"  # -> '76%'

    # -----------------------------------------------------------------------
    # Persist the result so the evaluation harness can read it back.
    # -----------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
