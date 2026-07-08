import argparse
from pathlib import Path

# Import the high-level tools that have been prepared in `tools.py`
from tools import (
    get_risk_weighted_assets,
    calculate_tier1_decline_to_reach_8pct,
)


def main() -> str:
    """Execute the *canonical* sequence of tool calls that solves the task.

    Steps:
    1. Query the synthetic SQLite database for the amount of risk-weighted
       assets (RWA) held by GS Bank USA as of 2013.
    2. Feed that RWA figure into the domain-specific arithmetic helper that
       determines the necessary decline in Tier-1 capital for the capital ratio
       to drop to 8 % while RWA stay constant.
    3. Return the result as a plain string so that the evaluation harness can
       compare it against the expected answer.
    """

    # ------------------------------------------------------------------
    # Step 1 – retrieve RWA for the reference year (2013)
    # ------------------------------------------------------------------
    rwa_2013_millions = get_risk_weighted_assets(2013)

    # ------------------------------------------------------------------
    # Step 2 – compute the Tier-1 capital decline required to reach 8 %
    # ------------------------------------------------------------------
    decline_millions = calculate_tier1_decline_to_reach_8pct(rwa_2013_millions)

    # Convert to string for output / evaluation
    return str(decline_millions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = main()

    # Ensure the output directory exists then write the answer.
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer, encoding="utf-8")
