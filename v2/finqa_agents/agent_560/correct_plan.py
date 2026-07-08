import argparse
from tools import get_metric_value_for_year, compute_percent_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: fetch the needed metric values for 2007 and 2008
    metric_key = "total_intangibles_2014_net"
    val_2007 = get_metric_value_for_year(2007, metric_key)
    val_2008 = get_metric_value_for_year(2008, metric_key)

    if val_2007 is None or val_2008 is None:
        raise ValueError("Required metric values not found in the database")

    # Step 2: compute percentage change
    growth_pct = compute_percent_change(val_2007, val_2008)

    # Step 3: round to the nearest whole percent as expected
    answer = f"{round(growth_pct):d}%"

    # Step 4: output the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
