import argparse
from statistics import mean

from tools_augmented import (
    resolve_metric_name,
    get_metric_values,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover the canonical metric identifier for the human label that
    #    appears in the scenario description.  This deliberately forces a
    #    first tool call so that downstream logic can remain metric-name
    #    agnostic.
    # ------------------------------------------------------------------
    human_label = "Net provision for interest and penalties"
    metric_name = resolve_metric_name(human_label)

    # ------------------------------------------------------------------
    # 2) Pull the yearly figures for the time-window that the question asks
    #    about (2015-12-31 through 2017-12-31, i.e. fiscal years 2015-2017).
    # ------------------------------------------------------------------
    start_year, end_year = 2015, 2017
    provisions_dict = get_metric_values(metric_name, start_year, end_year)

    expected_years = {2015, 2016, 2017}
    missing = expected_years.difference(provisions_dict)
    if missing:
        raise RuntimeError(
            f"Augmented DB does not contain provision data for years: {sorted(missing)}"
        )

    # ------------------------------------------------------------------
    # 3) Compute the arithmetic mean and round to one decimal place, matching
    #    the required answer formatting (“30.7”).
    # ------------------------------------------------------------------
    avg_value = round(mean(provisions_dict.values()), 1)

    with open(args.output, "w") as f:
        f.write(str(avg_value))


if __name__ == "__main__":
    main()
