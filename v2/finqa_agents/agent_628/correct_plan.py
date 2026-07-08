import argparse
from tools import get_operating_cash_flow, compute_percentage_change

"""
correct_plan.py

Implements the reference (ground-truth) procedure for answering the
question:
    "What is the percentage change in cash flow from operating activities
     from 2006 to 2007?"

The code is intentionally written to mimic the reasoning path an agent is
expected to follow using the exposed tools:
    1. Fetch the 2007 operating cash-flow value via `get_operating_cash_flow`.
    2. Fetch the 2006 operating cash-flow value the same way.
    3. Pass both numbers to `compute_percentage_change` to obtain the final
       answer string formatted with a trailing "%".
    4. Persist the answer to the path supplied via `--output`.

No direct SQL access or hard-coded numeric answers are used; everything goes
through the public tool interface.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Ground-truth plan that uses tools to compute the requested percentage change.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: Retrieve operating cash-flow numbers from the database.
    # ------------------------------------------------------------------
    cash_flow_2007 = get_operating_cash_flow(2007)
    cash_flow_2006 = get_operating_cash_flow(2006)

    # ------------------------------------------------------------------
    # Step 3: Compute the percentage change using the dedicated utility.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(cash_flow_2007, cash_flow_2006)

    # ------------------------------------------------------------------
    # Step 4: Persist the answer so that the evaluation framework can
    #         compare it against the agent's result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()