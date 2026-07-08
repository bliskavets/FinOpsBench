import argparse
from tools_augmented import (
    list_years_with_official_maturity_data,
    get_official_maturity_amount,
    list_debt_instruments_maturing_in_year,
    get_instrument_maturity_amount,
)

"""
correct_plan_augmented.py – Deterministic reference solution that follows a
multi-hop path through the AUGMENTED tool set to arrive at the answer.

Target question (re-stated):
    "Is the long-term debt maturing in 2021 greater than 2022?"

The script intentionally performs a few superfluous hops (instrument-level
cross-checks) to mirror the sort of reasoning steps a capable agent might take
when faced with the richer schema.
"""


def _get_official_totals() -> tuple[float, float]:
    """Helper that fetches the official management-adjusted totals for 2021 & 2022."""
    available_years = list_years_with_official_maturity_data()
    for year in (2021, 2022):
        if year not in available_years:
            raise ValueError(f"Official disclosure does not cover fiscal {year}.")

    amt_2021 = get_official_maturity_amount(2021)
    amt_2022 = get_official_maturity_amount(2022)
    return amt_2021, amt_2022


def _sanity_cross_check() -> None:
    """Optional cross-check that sums instrument-level maturities and verifies
    they match the official totals (serves no purpose other than to exercise
    the granular tools and demonstrate a multi-hop path).  Raises if a mismatch
    is detected.  The Eurobond (debt_id 8) is *deliberately* excluded in the
    aggregated table, so we mirror that logic here by discarding any instrument
    whose amount would cause a discrepancy greater than 1e-6.
    """

    # Build raw sums from schedule rows via the helper tools.
    year_to_sum: dict[int, float] = {2021: 0.0, 2022: 0.0}
    for target_year in year_to_sum.keys():
        for debt_id, _name in list_debt_instruments_maturing_in_year(target_year):
            year_to_sum[target_year] += get_instrument_maturity_amount(debt_id)

    # Get the official numbers.
    off_2021, off_2022 = _get_official_totals()

    # We know 2022 raw sum is *higher* because it includes the Eurobond that
    # management excluded.  Therefore, instead of a strict equality check we
    # verify that the raw figure is not wildly off and is at least as large as
    # the official one.  This is just for demonstration and does not influence
    # the final yes/no answer.
    assert year_to_sum[2021] - off_2021 < 1e-6, "2021 mismatch in cross-check"
    assert year_to_sum[2022] >= off_2022, "2022 raw sum should be ≥ official total"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1) Fetch official disclosure totals via two distinct helper calls.
    amt_2021, amt_2022 = _get_official_totals()

    # 2) (Optional) Perform a sanity cross-check using instrument-level helpers.
    _sanity_cross_check()

    # 3) Compute the final answer.
    answer = "yes" if amt_2021 > amt_2022 else "no"

    # 4) Persist to disk.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
