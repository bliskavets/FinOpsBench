import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import the *augmented* high-level tools.  These are the only primitives an
# autonomous agent will have access to when interacting with the environment.
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    get_metric_id,
    get_metric_value,
    signed_net_income_change,  # helper built on top of lower-level tools
)


# ---------------------------------------------------------------------------
# Reference solution for the *augmented* setup
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Step-1: Resolve the internal company identifier for the narrative entity.
    company_name = "Entergy Louisiana"
    cid = find_company_id(company_name)

    # Step-2: Obtain Net-Revenue for 2011 via the metric abstraction.
    net_revenue_metric_id = get_metric_id("net_revenue")
    net_revenue_2011 = get_metric_value(cid, net_revenue_metric_id, 2011)  # millions USD

    # Step-3: Fetch the signed ΔNet-Income (already applies +/-) for 2011.
    delta_net_income_2011 = signed_net_income_change(cid, 2011)  # millions USD

    # Step-4: Compute the change in Net-Income margin in *percentage points*.
    change_pp = round((delta_net_income_2011 / net_revenue_2011) * 100, 1)

    # Step-5: Persist answer for the evaluation harness.
    Path(args.output).write_text(str(change_pp))


if __name__ == "__main__":
    main()
