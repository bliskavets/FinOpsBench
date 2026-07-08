import argparse
import sys

# Import the public-facing tools created in tools.py
from tools import (
    get_days_of_sales_outstanding,
    calculate_percentage_change,
)


def main(output_path: str) -> None:
    """Compute the percent change in Days of Sales Outstanding (DSO) from
    fiscal-year 2014 to fiscal-year 2015 using the provided abstraction tools.
    The final answer is persisted to *output_path*.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Retrieve atomic facts via tools
    # ------------------------------------------------------------------
    dso_2015 = get_days_of_sales_outstanding(2015)
    dso_2014 = get_days_of_sales_outstanding(2014)

    # ------------------------------------------------------------------
    # 2️⃣  Derive the required metric (percent change) via tool utility
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(dso_2015, dso_2014, decimals=1)

    # ------------------------------------------------------------------
    # 3️⃣  Persist answer so the evaluation harness can verify it later
    # ------------------------------------------------------------------
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(answer)
    except OSError as err:
        print(f"Unable to write answer to {output_path}: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan that answers the DSO percent-change question using high-level tools.")
    parser.add_argument("--output", required=True, help="Path where the computed answer should be written.")
    args = parser.parse_args()

    main(args.output)
