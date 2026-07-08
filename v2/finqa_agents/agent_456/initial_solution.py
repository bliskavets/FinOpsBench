import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The values below are taken from the Scenario's table that accompanies the
    # narrative description of the fleet.  They are the "approximate number of
    # vehicles" for each business line.
    #
    #     residential       : 7,200 vehicles
    #     large-container   : 4,150 vehicles    (approximate)
    #
    # The task is to find the ratio of the number of residential vehicles to the
    # number of large-container vehicles.  Once the raw ratio is obtained we
    # present it rounded to two decimal places, as is customary for such
    # disclosures in financial reporting.

    residential_vehicles = 7200
    large_container_vehicles = 4150  # approximate figure from the table

    ratio = residential_vehicles / large_container_vehicles
    ratio_rounded = round(ratio, 2)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio_rounded))


if __name__ == "__main__":
    main()