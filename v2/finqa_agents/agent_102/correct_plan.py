import argparse

"""correct_plan.py

This script demonstrates the *reference reasoning chain* an agent is expected
to follow by invoking only the high-level tools defined in tools.py.  No raw
SQL or hidden knowledge is used.  The steps are:

1. Retrieve Citigroup’s operating-lease obligation for 2009.
2. Retrieve the same metric for 2010.
3. Compute the percentage increase between the two figures.
4. Round to one decimal place and append a percent sign so the result matches
   the expected verbal answer format (e.g. "10.6%").

Run the script with ``--output <path>`` to write the answer into a text file.
"""

from pathlib import Path

# Import the public tools that an agent will have access to.
from tools import (
    get_operating_lease_obligation,
    compute_percentage_increase,
)


def main(output_path: str) -> str:
    """Execute the reference solution and persist the answer to *output_path*."""

    # ------------------------------------------------------------------
    # Step 1–2: Gather the raw numbers through the provided abstractions.
    # ------------------------------------------------------------------
    obligation_2009 = get_operating_lease_obligation(2009)
    obligation_2010 = get_operating_lease_obligation(2010)

    # --------------------------------------------------------------
    # Step 3: Derive the percentage increase using the helper tool.
    # --------------------------------------------------------------
    pct_increase = compute_percentage_increase(obligation_2009, obligation_2010)

    # --------------------------------------------------------------
    # Step 4: Format the answer exactly as it is expected.
    # --------------------------------------------------------------
    answer_str = f"{pct_increase:.1f}%"

    # Persist the answer so the evaluation harness can pick it up.
    Path(output_path).write_text(answer_str, encoding="utf-8")

    return answer_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the reference plan to obtain the final answer.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
