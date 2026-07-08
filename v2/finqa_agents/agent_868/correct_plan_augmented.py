import argparse
import re
from typing import List

# Import tools from the augmented toolkit
from tools_augmented import (
    list_years_with_component_data,
    list_component_types,
    get_component_fair_value,
    get_total_fair_value_summary,
)


def compute_growth_rate(old: float, new: float) -> float:
    """Return percentage change from old -> new."""
    return (new - old) / old * 100.0


def format_pct(value: float, decimals: int = 1) -> str:
    """Format float as a percentage string, drop trailing .0 if present."""
    formatted = f"{value:.{decimals}f}%"
    return re.sub(r"(?<=\d)\.0%$", "%", formatted)


def _get_total_for_year(year: int, component_types: List[str]) -> float:
    """Attempt to fetch the pre-computed total; otherwise aggregate components."""
    try:
        return get_total_fair_value_summary(year)
    except ValueError:
        # Need to aggregate components one by one -> extra hops
        return sum(get_component_fair_value(year, ctype) for ctype in component_types)


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate of RSU grant-date fair value from 2013 to 2014 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover years that have any component data
    # ------------------------------------------------------------------
    years_available: List[int] = list_years_with_component_data()
    for needed in (2013, 2014):
        if needed not in years_available:
            raise ValueError(f"Year {needed} missing from DB (found {years_available})")

    # ------------------------------------------------------------------
    # 2. Discover component taxonomy so we know what to sum
    # ------------------------------------------------------------------
    component_types: List[str] = list_component_types()
    if not component_types:
        raise RuntimeError("No component types discovered – DB corrupted?")

    # ------------------------------------------------------------------
    # 3. Obtain totals for both years (may involve ≥2 tool hops per year)
    # ------------------------------------------------------------------
    total_2013 = _get_total_for_year(2013, component_types)
    total_2014 = _get_total_for_year(2014, component_types)

    # ------------------------------------------------------------------
    # 4. Compute growth rate and format
    # ------------------------------------------------------------------
    growth = compute_growth_rate(total_2013, total_2014)
    answer = format_pct(growth, decimals=1)

    # ------------------------------------------------------------------
    # 5. Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
