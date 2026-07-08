"""correct_plan_augmented.py

Compute the percent change in *net revenue* from fiscal year 2015 to 2016
using only the abstractions exposed in tools_augmented.py (which, in turn,
operate on the more complex augmented database).

The reasoning intentionally takes several hops:
    1. Discover which fiscal years are available.
    2. Verify that both 2015 and 2016 are present.
    3. For each of those years, list every financial component stored.
    4. Identify the component called "net_revenue".
    5. Fetch its monetary amount.
    6. Compute the percentage change utilising the helper tool.
    7. Persist the formatted answer (e.g. "6.01%") into the file provided
       via --output.

Execution
---------
python correct_plan_augmented.py --output <some_file>
"""

import argparse
from pathlib import Path

# Import ONLY the sanctioned abstractions — no direct SQL.
from tools_augmented import (
    list_years_with_financial_data,
    list_components_for_year,
    get_component_amount,
    compute_percent_change,
)

TARGET_YEARS = (2015, 2016)
TARGET_COMPONENT = "net_revenue"


def _ensure_years_exist() -> None:
    """Raise if the augmented DB does **not** contain all required years."""
    available = set(list_years_with_financial_data())
    missing = set(TARGET_YEARS) - available
    if missing:
        raise RuntimeError(f"Missing expected fiscal years in DB: {sorted(missing)}")


def _fetch_net_revenue(year: int) -> float:
    """Return the net‐revenue amount for *year* (in millions)."""
    components = list_components_for_year(year)
    if TARGET_COMPONENT not in components:
        raise RuntimeError(f"Component '{TARGET_COMPONENT}' absent for year {year}")
    return get_component_amount(year, TARGET_COMPONENT)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute percent change in net revenue 2015→2016.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Sanity-check that the DB contains 2015 & 2016.
    # ------------------------------------------------------------------
    _ensure_years_exist()

    # ------------------------------------------------------------------
    # 2. Retrieve net-revenue figures for each year.
    # ------------------------------------------------------------------
    net_2015 = _fetch_net_revenue(2015)
    net_2016 = _fetch_net_revenue(2016)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change with two-digit precision.
    # ------------------------------------------------------------------
    pct_change = compute_percent_change(net_2015, net_2016, rounding=2)

    # ------------------------------------------------------------------
    # 4. Persist the final, human-readable answer.
    # ------------------------------------------------------------------
    answer_str = f"{pct_change:.2f}%"  # e.g. "6.01%"
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
