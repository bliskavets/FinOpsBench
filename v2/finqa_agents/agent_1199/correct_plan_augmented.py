import argparse
from tools_augmented import (
    get_base_rent_after_year,
    get_total_future_base_rent,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of future minimum rental payments due after 2022 using *augmented* tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to output file where the answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Calculate the base-rent dollars (in millions) for all periods
    #    that *start* strictly after 2022.
    # ------------------------------------------------------------------
    payments_after_2022 = get_base_rent_after_year(2022)

    # ------------------------------------------------------------------
    # 2. Retrieve the grand-total future base-rent across *all* periods.
    # ------------------------------------------------------------------
    total_future_payments = get_total_future_base_rent()

    # ------------------------------------------------------------------
    # 3. Compute the share (rounded to nearest whole percent).
    # ------------------------------------------------------------------
    percentage = round(payments_after_2022 / total_future_payments * 100)

    answer = f"{percentage}%"  # "39%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
