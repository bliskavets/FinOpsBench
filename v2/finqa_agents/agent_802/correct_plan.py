import argparse
from tools import get_net_revenue, get_net_income_change

"""
correct_plan.py
--------------
This file contains a **reference implementation** of the reasoning chain that
leads to the answer for the question:

    "If the same changes to net income that occurred in 2015 compared to 2014
    recurred in 2016, what would 2016 net revenue have been?"

High-level reasoning steps implemented here:
1. Look-up the *actual* 2016 net revenue using the database abstraction
   `get_net_revenue(2016)`.
2. Retrieve the change in net income between 2015 and 2014 using
   `get_net_income_change(2015, 2014)`.  In the scenario this value is +0.6
   million USD.
3. Assume that the same +0.6 million change applied again in 2016; therefore we
   add this delta to the actual 2016 net revenue.
4. The expected answer is expressed as a whole number of millions, so we round
   to the nearest integer (standard Python `round`, then cast to `int`).
5. Write the result to the file path supplied via the `--output` CLI argument.
"""


def main():
    parser = argparse.ArgumentParser(description="Compute hypothetical 2016 net revenue")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step-1: fetch factual data through the provided tools ------------------
    actual_2016_net_rev = get_net_revenue(2016)              # millions USD
    income_delta_15_vs_14 = get_net_income_change(2015, 2014)  # millions USD

    # Step-2: apply the hypothetical adjustment --------------------------------
    hypothetical_2016_net_rev = actual_2016_net_rev + income_delta_15_vs_14

    # Step-3: format the answer -------------------------------------------------
    # The reference answer is an integer valued in millions, e.g. "2439"
    answer_str = str(int(round(hypothetical_2016_net_rev)))

    # Step-4: persist to the requested output path -----------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
