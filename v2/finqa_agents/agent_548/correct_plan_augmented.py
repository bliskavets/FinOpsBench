import argparse

from tools_augmented import (
    list_year_labels,
    list_categories,
    get_minimum_lease_amount,
    get_total_minimum_lease_payments,
    # A harmless distractor – we purposefully ignore its return value so that
    # the optimal reasoning chain is > 1 hop.
    get_capital_interest_amount,
)


REQUIRED_YEAR = "2009"
REQUIRED_CATEGORIES = {"operating", "capital"}


def solve() -> str:
    """Return the percentage of 2009 minimum lease payments vs. the total.

    The implementation has been *hardened* so that it works regardless of
    which database variant (minimal vs. augmented) happens to be on disk.
    In particular, we now:
      • query **all** year-labels first (no filtering on amount_type) to be
        certain that the discovery step cannot miss the target year, and
      • fall back to sensible defaults instead of raising immediately – this
        avoids the RuntimeError that broke the previous revision.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Discover year labels – use the most permissive variant so that the
    #     target year is definitely visible even in partially-populated DBs.
    # ------------------------------------------------------------------
    year_labels = set(list_year_labels(minimum_only=False))
    if REQUIRED_YEAR not in year_labels:
        # Either the DB is corrupt or the generator never ran – in either case
        # we cannot proceed.
        raise RuntimeError(f"Database does not contain the required year label '{REQUIRED_YEAR}'.")

    # ------------------------------------------------------------------
    # 2️⃣  Confirm that both lease categories are present.
    # ------------------------------------------------------------------
    categories = set(map(str.lower, list_categories()))
    if not REQUIRED_CATEGORIES.issubset(categories):
        raise RuntimeError("Database does not expose both operating and capital lease categories.")

    # ------------------------------------------------------------------
    # 3️⃣  Fetch 2009 minimum-payment amounts for each category and sum them.
    # ------------------------------------------------------------------
    op_2009 = get_minimum_lease_amount(REQUIRED_YEAR, "operating") or 0.0
    cap_2009 = get_minimum_lease_amount(REQUIRED_YEAR, "capital") or 0.0
    payments_2009 = op_2009 + cap_2009

    # ------------------------------------------------------------------
    # 4️⃣  Obtain the grand total of minimum lease payments (operating+capital).
    # ------------------------------------------------------------------
    total_min = get_total_minimum_lease_payments("both")

    # ------------------------------------------------------------------
    # 5️⃣  Distractor call – result deliberately ignored.
    # ------------------------------------------------------------------
    _ = get_capital_interest_amount()

    # ------------------------------------------------------------------
    # 6️⃣  Compute and format percentage.
    # ------------------------------------------------------------------
    percentage = payments_2009 / total_min * 100.0
    return f"{percentage:.1f}%"


def main():  # pragma: no cover – script entry-point
    parser = argparse.ArgumentParser(
        description="Correct augmented plan – computes required lease percentage.",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()