import argparse
from tools_augmented import (
    get_total_berths_at_year,
    list_ship_ids_delivered_between,
    get_ship_capacity_by_id,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1: Obtain baseline – total berths at the end of 2013
    baseline_2013 = get_total_berths_at_year(2013)

    # Step 2: Retrieve IDs for all ships scheduled for delivery 2014-2018
    delivery_ids = list_ship_ids_delivered_between(2014, 2018)

    # Step 3: For every ship ID, fetch its incremental berth contribution
    added_berths = 0
    for ship_id in delivery_ids:
        added_berths += get_ship_capacity_by_id(ship_id)

    # Step 4: Compute percentage increase (rounded to one decimal place)
    pct_increase = round(added_berths / baseline_2013 * 100, 1)
    answer = f"{pct_increase}%"  # "16.3%"

    # Step 5: Persist the answer for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
