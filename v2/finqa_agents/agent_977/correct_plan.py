import argparse

from tools import get_rsu_fair_value


def compute_percent_change(old_value: float, new_value: float) -> float:
    """Return the percent change from old_value to new_value."""
    return (new_value - old_value) / old_value * 100


def main(output_path: str):
    # Step 1 – obtain the needed RSU fair-value numbers via the provided tools.
    value_2016 = get_rsu_fair_value(2016)
    value_2017 = get_rsu_fair_value(2017)

    # Step 2 – compute the percentage change from 2016 → 2017.
    pct_change = compute_percent_change(value_2016, value_2017)

    # Step 3 – format to one decimal place as required.
    answer = f"{pct_change:.1f}%"

    # Persist the answer.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the RSU percent-change question using the provided tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()
    main(args.output)
