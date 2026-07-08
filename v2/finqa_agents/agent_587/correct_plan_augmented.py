import argparse

from tools_augmented import (
    get_year_id,
    get_balance_amount,
    get_liability_amount,
)


def main():
    """Derive the requested difference using the augmented tool set.

    Steps (all expressed in millions of USD):
      1. Map calendar year 2015 -> surrogate year_id (dimensional FK)
      2. Retrieve balance of uncertain tax positions at 31-Dec-2015
      3. Retrieve liability for uncertain tax positions that would impact the
         effective tax rate (same year)
      4. Compute difference  (balance – liability)
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Translate 2015 into the internal surrogate key used by the fact tables
    # ------------------------------------------------------------------
    calendar_year = 2015
    year_id = get_year_id(calendar_year)

    # ------------------------------------------------------------------
    # 2. Pull the year-end balance figure from fact_utr_balance
    # ------------------------------------------------------------------
    balance_dec31 = get_balance_amount(year_id, "balance_dec31")

    # ------------------------------------------------------------------
    # 3. Pull the liability disclosure figure from fact_utr_liability
    # ------------------------------------------------------------------
    liability_effective_tax = get_liability_amount(
        year_id, "effective_tax_rate_impact"
    )

    # ------------------------------------------------------------------
    # 4. Compute the requested difference
    # ------------------------------------------------------------------
    difference = balance_dec31 - liability_effective_tax

    # Persist result
    with open(args.output, "w") as fout:
        fout.write(str(difference))


if __name__ == "__main__":
    main()
