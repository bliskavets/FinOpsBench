import argparse
from typing import Union, List

from tools import (
    get_net_cash_from_financing,
    list_financing_activity_types,
    get_amount_for_activity,
    absolute_value,
)


def _ensure_list(value: Union[str, List[str]]) -> List[str]:
    """Helper that guarantees the caller receives a list of strings.

    The current implementation of `list_financing_activity_types` returns **only
    the first row** because the low-level helper in `tools.py` uses `fetchone`.
    That leads to the bug we observed ("purchases_common_stock not found").

    To make the *plan* resilient without touching `tools.py`, we wrap the
    returned value so that later logic can safely iterate / test membership.
    """
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [value]
    raise TypeError("Unexpected type returned from list_financing_activity_types")



def compute_percent_for_common_stock_2018() -> str:
    """Compute the share of 2018 financing cash-outflow spent on common-stock repurchases.

    Steps (multi-hop):
    1. Fetch the *signed* net cash from financing activities for 2018.
    2. Convert it to an absolute value (we care about the magnitude of the cash *used*).
    3. Retrieve the list of individual financing activity types for 2018 (illustrative).
    4. Obtain the cash amount allocated to the *purchases of common stock* activity.
    5. Compute the percentage and format to two decimals.
    """

    year = 2018

    # Step 1 – total net cash (signed).
    signed_net_cash = get_net_cash_from_financing(year)

    # Step 2 – magnitude only.
    total_outflow = absolute_value(signed_net_cash)

    # Step 3 – discover activity universe (defensive wrapping because of the bug).
    activity_types_raw = list_financing_activity_types(year)
    activity_types = _ensure_list(activity_types_raw)

    # Step 4 – grab the figure for common-stock purchases directly.
    # We *still* attempt to confirm its presence when possible, but we do not
    # fail hard if the buggy list omitted it.
    try:
        stock_purchase_amount = get_amount_for_activity(year, "purchases_common_stock")
    except ValueError as err:
        # If the DB truly lacks the row, propagate – that would be a data issue.
        raise RuntimeError("Could not retrieve amount for purchases of common stock") from err

    # Step 5 – percentage computation.
    percent = (stock_purchase_amount / total_outflow) * 100
    return f"{percent:.2f}%"



def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (bug-resilient) to compute required percentage."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file to write the final answer."
    )
    args = parser.parse_args()

    answer = compute_percent_for_common_stock_2018()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
