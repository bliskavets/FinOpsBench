import argparse

from tools_augmented import (
    list_company_ids_by_role,
    get_outstanding_surety_bond,
    round_down_to_nearest_50,
    calculate_ratio,
)

def aggregate_outstanding_bonds(year: int) -> float:
    """Return the *combined* outstanding surety-bond amount (USD millions)
    for the investee **and** its parent in *year*.

    We purposely aggregate the two roles so that the agent must discover that
    the total outstanding amount is the sum of the numbers for both roles.
    """

    total = 0.0
    for role in ("investee", "parent"):
        company_ids = list_company_ids_by_role(role)
        for cid in company_ids:
            total += get_outstanding_surety_bond(cid, year)
    return total


def main() -> None:
    """Follow the multi-hop reasoning chain (using *only* public tools) to
    derive the requested 2010⁄2009 ratio of outstanding surety bonds.
    """

    parser = argparse.ArgumentParser(
        description="Compute ratio of outstanding surety bonds (2010 vs 2009) using augmented tool set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Destination file for the final answer",
    )
    args = parser.parse_args()

    # 1. Aggregate the investee + parent outstanding amounts for each year
    amount_2010 = aggregate_outstanding_bonds(2010)
    amount_2009 = aggregate_outstanding_bonds(2009)

    # 2. Mimic management's disclosure convention: round 2009 *down* to the
    #    nearest $50-million bucket.
    amount_2009_rounded = round_down_to_nearest_50(amount_2009)

    # 3. Compute the ratio, rounded to two decimal places
    ratio = calculate_ratio(amount_2010, amount_2009_rounded, decimals=2)

    # 4. Persist the answer exactly (e.g., "1.14")
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(ratio))


if __name__ == "__main__":
    main()
