import argparse

from tools import fetch_periods_within_range, get_rent_obligation, compute_range

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1) Identify the relevant periods (2008-2012 inclusive)
    target_periods = fetch_periods_within_range(2008, 2012)

    # 2) Pull the rent obligation for each of those periods
    rent_values = [get_rent_obligation(p) for p in target_periods]

    # 3) Compute the mathematical range (max - min)
    range_value = compute_range(rent_values)

    # 4) Format exactly as in the reference answer (omit decimals if .0)
    answer = str(int(range_value)) if range_value.is_integer() else f"{range_value:.1f}"

    # 5) Write answer to specified file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()