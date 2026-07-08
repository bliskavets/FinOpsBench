import argparse

from tools_augmented import (
    lookup_country_code,
    lookup_rate_type_id,
    fetch_average_rate,
    calculate_rate_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # --- Step 1: resolve reference identifiers ---
    # Resolve country name → country code
    us_code = lookup_country_code("United States")
    # Resolve rate type name → rate_type_id
    ff_id = lookup_rate_type_id("Federal Funds")

    # --- Step 2: fetch the concrete rates needed ---
    rate_2009 = fetch_average_rate(us_code, 2009, ff_id)
    rate_2008 = fetch_average_rate(us_code, 2008, ff_id)

    # --- Step 3: compute the required change (percentage-points) ---
    change_pp = calculate_rate_difference(rate_2009, rate_2008)

    # Format answer with one decimal place, matching expected output (e.g. "-1.8")
    answer = f"{change_pp:.1f}"

    # --- Step 4: persist the answer ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
