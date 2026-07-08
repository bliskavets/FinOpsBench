import argparse

from tools_augmented import (
    list_available_years,
    get_year_id,
    get_average_spot_rate_by_year_id,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be stored",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the internal *year_id* values for 2015 and 2016.
    #    We purposefully do *not* hard-code the IDs because the augmented
    #    environment might shuffle or expand the `years` table. Instead we
    #    query it via the public helper `get_year_id()`.
    # ------------------------------------------------------------------

    year_id_2015 = get_year_id("2015")
    year_id_2016 = get_year_id("2016")

    if year_id_2015 is None or year_id_2016 is None:
        raise RuntimeError("Could not locate the required years in the DB.")

    # ------------------------------------------------------------------
    # 2. Retrieve the *average spot rates* using those internal IDs.
    # ------------------------------------------------------------------

    spot_2015 = get_average_spot_rate_by_year_id(year_id_2015)
    spot_2016 = get_average_spot_rate_by_year_id(year_id_2016)

    if spot_2015 is None or spot_2016 is None:
        raise RuntimeError("Average spot rate missing for 2015 or 2016.")

    # ------------------------------------------------------------------
    # 3. Compute the rounded percentage change via the utility tool.
    # ------------------------------------------------------------------

    answer = calculate_percentage_change(spot_2015, spot_2016)

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the evaluation harness can consume it.
    # ------------------------------------------------------------------

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
