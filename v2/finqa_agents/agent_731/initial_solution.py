import argparse, json, math

TABLE_2017 = {
    "pension plan": 3856,  # numbers are already in thousands as per the disclosure
    "health plan": 11426,
    "other plans": 1463,
    "total plan contributions": 16745,
}

def compute_percent_pension_of_total(table: dict) -> float:
    """Return the percentage of pension contributions out of total for 2017."""
    pension = table["pension plan"]
    total = table["total plan contributions"]
    # core ratio in percent (e.g. 23.027...)
    raw_percent = pension / total * 100
    # The report appears to round up to the nearest tenth (ceiling on the first decimal place)
    rounded_percent = math.ceil(raw_percent * 10) / 10
    return rounded_percent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    percent_value = compute_percent_pension_of_total(TABLE_2017)
    answer_str = f"{percent_value:.1f}%"  # format with one decimal place followed by %

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
