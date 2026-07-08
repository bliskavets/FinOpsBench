import argparse
from tools_augmented import (
    list_in_scope_period_labels,
    find_period_label,
    get_nol_amount,
    get_total_nol_for_jurisdiction,
    calculate_percentage,
)


def solve() -> str:
    """Compute the percentage of federal NOL carry-forwards expiring between
    2009-2013 relative to the total federal NOL carry-forwards that remain
    within the company’s 20-year carry-forward window (2004-2023).

    Multi-hop trajectory through the augmented tool set:
        1. Ask which period ranges are in-scope (demonstrates discovery).
        2. Resolve the concrete label for the 2009-2013 range via
           `find_period_label` (indirection instead of hard-coding).
        3. Retrieve the federal NOL amount for that period.
        4. Obtain the *aggregate* federal NOL across all in-scope periods
           using the `get_total_nol_for_jurisdiction` helper (different path
           than the non-augmented solution).
        5. Convert (3) / (4) to a percentage string.
    """

    # 1. List all in-scope period labels (not strictly required for the math
    #    but shows exploration of the schema).
    in_scope_periods = list_in_scope_period_labels()
    if not in_scope_periods:
        raise RuntimeError("No in-scope periods returned from DB – data error.")

    # 2. Resolve the specific label for the 2009-2013 window.
    label_2009_2013 = find_period_label(2009, 2013)
    if label_2009_2013 not in in_scope_periods:
        raise RuntimeError("2009-2013 period unexpectedly flagged as out-of-scope.")

    # 3. Fetch federal NOL amount for the target period (in thousands).
    federal_target = get_nol_amount(label_2009_2013, jurisdiction="federal")

    # 4. Compute aggregate federal NOL for *all* in-scope periods.
    federal_total = get_total_nol_for_jurisdiction("federal", in_scope_only=True)

    # 5. Translate to percentage with two decimal places (returns string with %).
    return calculate_percentage(federal_target, federal_total, ndigits=2)


def main():
    parser = argparse.ArgumentParser(description="Run the reference solution over the augmented DB.")
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()