import argparse
from pathlib import Path

# Import augmented tools
from tools_augmented import (
    get_metric_id,
    get_region_id,
    get_year_id,
    get_production_metric_value,
    subtract,
)


def main() -> None:
    """Entry-point for computing the change in sour-crude percentage between
    2012 and 2011 using the *augmented* tool-set.
    """
    parser = argparse.ArgumentParser(
        description="Compute the change (2012 – 2011) in percentage of sour crude production using augmented DB/tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final numeric answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-0: Resolve foreign-key IDs via dedicated dimension helpers.
    # ------------------------------------------------------------------
    metric_id = get_metric_id("sour_pct")
    region_id = get_region_id("US")
    year_id_2012 = get_year_id(2012)
    year_id_2011 = get_year_id(2011)

    # ------------------------------------------------------------------
    # Step-1: Fetch the fact values for each year.
    # ------------------------------------------------------------------
    pct_2012 = get_production_metric_value(year_id_2012, metric_id, region_id)
    pct_2011 = get_production_metric_value(year_id_2011, metric_id, region_id)

    # ------------------------------------------------------------------
    # Step-2: Compute the change via arithmetic helper.
    # ------------------------------------------------------------------
    change = subtract(pct_2012, pct_2011)

    # ------------------------------------------------------------------
    # Step-3: Persist answer for evaluation harness.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(change), encoding="utf-8")


if __name__ == "__main__":
    main()
