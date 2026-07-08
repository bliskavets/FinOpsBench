import argparse
from pathlib import Path

from tools import (
    get_company_total_capability,
    get_entergy_system_total_capability,
    calculate_percentage,
)


# ---------------------------------------------------------------------------
# correct_plan.py (BASE environment)
# ---------------------------------------------------------------------------
# This script contains the *ground-truth* reasoning chain – expressed as plain
# Python – that an agent is expected to discover by combining the available
# tools.  It reproduces the answer to the question:
#   "what percent of the total owned and leased capability is owned by
#    entergy louisiana?"
# The implementation purposefully invokes the tools exactly as an agent should
# do, thereby serving as an oracle for automated evaluation.
# ---------------------------------------------------------------------------

def solve() -> str:
    """Return the final answer as a percentage string (with one decimal)."""
    # 1. Retrieve Entergy Louisiana's capability (MW).
    louisiana_capability = get_company_total_capability("entergy louisiana")

    # 2. Retrieve the total capability of the entire Entergy system.
    system_total_capability = get_entergy_system_total_capability()

    # 3. Compute the percentage share (rounded to one decimal place).
    percentage = calculate_percentage(louisiana_capability, system_total_capability, decimals=1)

    # 4. Format as requested (e.g., "26.5%").
    return f"{percentage}%"


def main(output_path: str):
    answer = solve()
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be stored.")
    args = parser.parse_args()
    main(args.output)
