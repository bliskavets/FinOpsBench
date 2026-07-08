import argparse
from tools import list_years_with_vested_units, get_vested_units_for_year, compute_average


def main():
    parser = argparse.ArgumentParser(description="Compute the answer using provided tools")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Discover the fiscal years for which vested-unit data exists.
    # ------------------------------------------------------------------
    years_available = list_years_with_vested_units()

    # ------------------------------------------------------------------
    # Step-2: Retrieve the vested-unit figure for each relevant year.
    # ------------------------------------------------------------------
    vested_units = []
    for yr in years_available:
        # The question explicitly asks for 2011-2013 inclusive.  If the
        # database were to contain additional years, we guard against that
        # here so the logic remains robust.
        if 2011 <= yr <= 2013:
            vested_units.append(get_vested_units_for_year(yr))

    # ------------------------------------------------------------------
    # Step-3: Compute the arithmetic mean rounded to one decimal place.
    # ------------------------------------------------------------------
    answer = compute_average(vested_units)

    # ------------------------------------------------------------------
    # Output the result as a plain string so that the auto-grader can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
