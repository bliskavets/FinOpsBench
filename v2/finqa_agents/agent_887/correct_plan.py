import argparse

# Import the public tools that abstract database access
from tools import get_fleet_event_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Correct plan (human reasoning expressed as code)
    # ------------------------------------------------------------------
    # 1. For the year 2016 and the MAINLINE fleet we must retrieve:
    #       • total deliveries   (positive contribution)
    #       • total retirements  (negative contribution)
    # 2. The net change is deliveries − retirements
    # ------------------------------------------------------------------

    YEAR = 2016
    FLEET = "mainline"

    deliveries = get_fleet_event_count(YEAR, FLEET, "delivery")
    retirements = get_fleet_event_count(YEAR, FLEET, "retirement")

    net_change = deliveries - retirements

    # Write the numeric answer as a string
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(net_change))


if __name__ == "__main__":
    main()
