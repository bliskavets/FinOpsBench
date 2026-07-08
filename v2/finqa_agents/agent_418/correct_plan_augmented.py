import argparse
from pathlib import Path
from tools_augmented import (
    get_financial_item_amount,
    convert_million_to_billion,
    get_turnover_by_description,
    compute_quarterly_cash_flow,
)

"""
correct_plan_augmented.py
=========================
Derives the Q1-2012 cash-flow generated from the 12-31-2011 consolidated
receivables balance assuming four turns per year, using ONLY the high-level
helpers exposed in *tools_augmented.py*.

Multi-hop reasoning path implemented
------------------------------------
1. Pull the 2011 receivables-collected figure *in millions* of USD.
2. Convert that value to *billions* (maintains 1-decimal precision).
3. Obtain the turnover assumption that applies to railroad receivables by
   searching on the description keyword "railroad receivable".
4. Feed both inputs into the cash-flow calculator to obtain the expected
   first-quarter cash inflow.
5. Persist the answer.
"""


def main(output_path: str):
    # ------------------------------------------------------------------
    # Step 1 – Retrieve 2011 receivables collected (stored in *millions*)
    # ------------------------------------------------------------------
    rcv_million_2011 = get_financial_item_amount(
        2011, "receivables_collected", units="million"
    )

    # ------------------------------------------------------------------
    # Step 2 – Convert the amount to billions for easier interpretation
    # ------------------------------------------------------------------
    rcv_billion_2011 = convert_million_to_billion(rcv_million_2011)

    # ------------------------------------------------------------------
    # Step 3 – Identify the relevant turnover assumption (should be 4.0)
    # ------------------------------------------------------------------
    turnover = get_turnover_by_description("railroad receivable")

    # ------------------------------------------------------------------
    # Step 4 – Compute the cash expected to be realised in Q1-2012
    # ------------------------------------------------------------------
    q1_cash_flow_billion = compute_quarterly_cash_flow(
        annual_receivables_billion=rcv_billion_2011, turnover=turnover
    )

    # ------------------------------------------------------------------
    # Step 5 – Write the result so tests can pick it up
    # ------------------------------------------------------------------
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(str(q1_cash_flow_billion), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the computed answer")
    args = parser.parse_args()

    main(args.output)
