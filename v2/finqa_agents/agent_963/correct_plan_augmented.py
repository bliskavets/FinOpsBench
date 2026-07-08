import argparse

from tools_augmented import (
    find_year_id,
    get_maturity_amount_for_yearsegment,
)


def _fetch_scheduled_amount(year_label: str) -> int:
    """Helper that goes from a human-readable year label to the *scheduled* maturity amount.

    Steps performed (multi-hop):
    1. Translate the label to the internal `year_id` via `find_year_id`.
    2. Look up the amount for that `year_id` restricted to the *scheduled* segment
       using `get_maturity_amount_for_yearsegment`.
    """
    year_id = find_year_id(year_label)
    if year_id is None:
        raise ValueError(f"Year label '{year_label}' not found in DB.")

    amount = get_maturity_amount_for_yearsegment(year_id, segment="scheduled")
    if amount is None:
        raise ValueError(
            f"No scheduled maturity amount found for year label '{year_label}'."
        )
    return amount


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute how much the annual long-term-debt maturity payments increased "
            "from 2019 to 2024 and beyond using the *augmented* toolbox."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Multi-hop retrieval for each relevant year label
    amount_2019 = _fetch_scheduled_amount("2019")
    amount_2024_plus = _fetch_scheduled_amount("2024 and thereafter")

    increase = amount_2024_plus - amount_2019  # still in thousands
    answer_str = f"{increase} thousand"

    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
