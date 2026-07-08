import argparse
from tools_augmented import (
    find_indicator_id,
    list_known_sources,
    get_indicator_value,
    compute_percent_change,
)

"""correct_plan_augmented.py
This script demonstrates the *canonical* multi-hop chain of calls that an
agent has to perform (using the **augmented** abstraction layer) in order to
answer the question:

    "By what percent did the risk-free interest rate increase between 2004 and
    2006?"

Steps taken
-----------
1. Resolve the indicator identifier corresponding to the textual description
   "risk-free interest rate".  The helper `find_indicator_id` also supports
   aliases but here we purposefully use the canonical name to keep the path
   deterministic.
2. Inspect the catalogue of data sources with `list_known_sources` and pick the
   authoritative source `source_id == 1` (the script asserts its presence to
   mimic the reasoning an agent should do).
3. Retrieve the numeric values for 2004 and 2006 via `get_indicator_value`.
4. Compute the percentage change using the maths utility that mirrors the one
   exposed to the agent (`compute_percent_change`).
5. Format the answer with two decimal places followed by the percent sign, as
   seen in the reference answer.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – obtain the internal identifier for our financial metric.
    # ---------------------------------------------------------------------
    indicator_name = "risk-free interest rate"
    indicator_id = find_indicator_id(indicator_name)
    if indicator_id is None:
        raise RuntimeError(f"Could not resolve indicator id for '{indicator_name}'.")

    # ---------------------------------------------------------------------
    # Step 2 – verify that the authoritative data source exists.
    # ---------------------------------------------------------------------
    sources = list_known_sources()
    authoritative_source = next((s for s in sources if s["source_id"] == 1), None)
    if authoritative_source is None:
        raise RuntimeError("Authoritative source_id=1 not present in the database.")

    # ---------------------------------------------------------------------
    # Step 3 – fetch the two yearly values (2004 → base, 2006 → end).
    # ---------------------------------------------------------------------
    rate_2004 = get_indicator_value(indicator_id, 2004, source_id=1)
    rate_2006 = get_indicator_value(indicator_id, 2006, source_id=1)

    # ---------------------------------------------------------------------
    # Step 4 – compute the percent increase.
    # ---------------------------------------------------------------------
    percent_increase = compute_percent_change(rate_2004, rate_2006)

    # ---------------------------------------------------------------------
    # Step 5 – format and persist the answer.
    # ---------------------------------------------------------------------
    answer = f"{percent_increase:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()