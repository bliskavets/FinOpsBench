import argparse
from typing import List

from tools_augmented import (
    filter_instruments_by_debt_type,
    get_maturity_amounts_for_instrument,
    identify_current_maturity_labels,
    get_total_debt_for_debt_type,
)

def compute_current_percentage(as_of_year: int = 2010) -> str:
    """Compute the percentage of *non-recourse* debt that is current.

    Parameters
    ----------
    as_of_year : int, optional
        Fiscal year-end that determines the definition of *current* (defaults
        to 2010 as required by the question).

    Returns
    -------
    str
        Percentage expressed as an integer followed by "%", e.g. "17%".
    """

    # ------------------------------------------------------------------
    # 1. Determine which maturity buckets qualify as *current*.
    # ------------------------------------------------------------------
    current_labels: List[str] = identify_current_maturity_labels(as_of_year)
    if not current_labels:
        raise ValueError("No maturity labels classified as current.")

    # ------------------------------------------------------------------
    # 2. Fetch the universe of *non-recourse* instruments.
    # ------------------------------------------------------------------
    nr_instrument_ids: List[int] = filter_instruments_by_debt_type("non-recourse")
    if not nr_instrument_ids:
        raise ValueError("No non-recourse instruments found in database.")

    # ------------------------------------------------------------------
    # 3. Aggregate the amount that matures within the *current* buckets.
    #    We intentionally go instrument-by-instrument to force the multi-hop
    #    tool usage rather than relying on the single aggregate SQL helper.
    # ------------------------------------------------------------------
    current_amount = 0.0
    for inst_id in nr_instrument_ids:
        maturity_map = get_maturity_amounts_for_instrument(inst_id)
        for lbl in current_labels:
            current_amount += maturity_map.get(lbl, 0.0)

    # ------------------------------------------------------------------
    # 4. Retrieve the total outstanding non-recourse debt.
    # ------------------------------------------------------------------
    total_nr_debt = get_total_debt_for_debt_type("non-recourse")
    if total_nr_debt == 0:
        raise ValueError("Total non-recourse debt is zero, cannot compute ratio.")

    # ------------------------------------------------------------------
    # 5. Compute and format the percentage.
    # ------------------------------------------------------------------
    percentage = round((current_amount / total_nr_debt) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer will be stored.")
    args = parser.parse_args()

    answer = compute_current_percentage()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
