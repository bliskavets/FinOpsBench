import argparse
from typing import List

# Import the abstractions ("tools") that the agent itself will later rely on.
from tools import (
    fetch_option_ids_by_year,
    get_option_attributes,
)

################################################################################
# correct_plan.py
# -----------------------------------------------------------------------------
# This script demonstrates a *reference* solution that relies **exclusively** on
# the public tool-APIs.  It purposefully follows a two-hop path:
#     1. Discover the identifiers of every option contract that expires in 2009
#        via `fetch_option_ids_by_year`.
#     2. Query each contract individually with `get_option_attributes` to obtain
#        its type (put/call) and average exercise price.
# -----------------------------------------------------------------------------
################################################################################

def compute_answer() -> str:
    """Return "yes" if the 2009 put options have a *higher* average price than
    the 2009 call options; otherwise return "no".
    """

    option_ids: List[int] = fetch_option_ids_by_year(2009)
    if not option_ids:
        raise RuntimeError("No option contracts found for the year 2009 – aborting.")

    put_prices: List[float] = []
    call_prices: List[float] = []

    # Second hop: retrieve granular attributes for each id discovered above.
    for opt_id in option_ids:
        attrs = get_option_attributes(opt_id)
        if attrs["option_type"].lower() == "put":
            put_prices.append(attrs["average_price"])
        elif attrs["option_type"].lower() == "call":
            call_prices.append(attrs["average_price"])

    if not put_prices or not call_prices:
        raise RuntimeError("Missing either put or call contracts for 2009 – cannot compare.")

    # According to the spec, if *any* put price is greater than *any* call price
    # we treat the answer as "yes".  Here, since there is exactly one of each in
    # the basic DB, a simple comparison of their (unique) values suffices.
    # In a scenario with multiple contracts we compare the average of each list.
    avg_put_price = sum(put_prices) / len(put_prices)
    avg_call_price = sum(call_prices) / len(call_prices)

    return "yes" if avg_put_price > avg_call_price else "no"


def main():
    parser = argparse.ArgumentParser(
        description="Reference implementation that answers the derivative-pricing question "
        "using only the public tool abstractions."
    )
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    answer = compute_answer().strip()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
