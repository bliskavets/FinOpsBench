import argparse

from tools_augmented import (
    get_total_additions_for_category,
    get_yearly_net_capex,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Reference solution for the *augmented* environment — computes the percentage of 2017 trucks & equipment additions relative to 2017 net capex (additions − sales)."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Step-1  Retrieve the required amounts using high-level tools
    # ------------------------------------------------------------
    # Numerator  ➜  2017 *additions* for trucks and equipment only
    trucks_additions_2017 = get_total_additions_for_category(
        "trucks and equipment", 2017
    )

    # Denominator ➜  2017 net capex (all categories, additions − sales)
    net_capex_2017 = get_yearly_net_capex(2017)

    # ------------------------------------------------------------
    # Step-2  Compute the desired percentage figure
    # ------------------------------------------------------------
    pct = compute_percentage(trucks_additions_2017, net_capex_2017, decimals=1)

    # ------------------------------------------------------------
    # Step-3  Format as string with the percent sign and persist
    # ------------------------------------------------------------
    answer = f"{pct}%"  # e.g. "35.9%"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
