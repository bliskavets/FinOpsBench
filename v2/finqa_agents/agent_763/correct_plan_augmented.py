import argparse
from pathlib import Path

# ---------------------------------------------------------
# Public tools from the *augmented* toolset
# ---------------------------------------------------------
from tools_augmented import (
    list_subsidiary_ids_excluding_country,
    filter_subsidiary_ids_by_currency,
    get_total_cash_for_subsidiaries_on,
    absolute_difference,
)

# The dates come directly from the question wording.
DATE_2007 = "2007-09-29"
DATE_2006 = "2006-09-30"


def compute_answer() -> float:
    """Implement the canonical multi-hop plan with the augmented tools."""

    # ------------------------------------------------------------------
    # 1) Identify *foreign* subsidiaries (country <> "US").
    # ------------------------------------------------------------------
    foreign_ids = list_subsidiary_ids_excluding_country("US")

    # ------------------------------------------------------------------
    # 2) From that set, keep only subsidiaries whose cash is **USD-denom**.
    # ------------------------------------------------------------------
    foreign_usd_ids = filter_subsidiary_ids_by_currency(foreign_ids, "USD")

    # ------------------------------------------------------------------
    # 3) Aggregate their cash balances at each of the two dates.
    # ------------------------------------------------------------------
    total_2007 = get_total_cash_for_subsidiaries_on(foreign_usd_ids, DATE_2007)
    total_2006 = get_total_cash_for_subsidiaries_on(foreign_usd_ids, DATE_2006)

    # ------------------------------------------------------------------
    # 4) Compute the absolute change between the two totals.
    # ------------------------------------------------------------------
    return absolute_difference(total_2007, total_2006)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute answer using augmented toolset")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_answer()

    # The expected output is a plain string (e.g. "2.4")
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
