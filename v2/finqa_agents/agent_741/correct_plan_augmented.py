import argparse
from tools_augmented import (
    list_commitment_types,
    get_commitment_amount_usd,
)


def compute_percentage_operating_leases_2015() -> str:
    """Return the percentage of 2015 commitments attributable to operating leases.

    Steps (multi-hop, mirroring the reasoning an agent must perform):
        1. Discover *every* commitment line-item for 2015               -> list_commitment_types.
        2. Convert each nominal amount into USD individually            -> get_commitment_amount_usd.
        3. Sum the USD figures to obtain the grand total for the year.
        4. Extract the USD amount for the specific target (operating
           leases) and compute its share of the total.
        5. Round to the nearest whole percent and format as a string.
    """
    YEAR = 2015

    # Hop-1: enumerate all commitment categories for 2015.
    commitment_types = list_commitment_types(YEAR)

    # Hop-2: convert each to USD and build a mapping.
    usd_amounts = {
        ctype: get_commitment_amount_usd(YEAR, ctype)
        for ctype in commitment_types
    }

    # Hop-3: compute grand total (USD basis).
    total_usd = sum(usd_amounts.values())

    # Safety check to avoid division by zero (should never happen).
    if total_usd == 0:
        raise RuntimeError("Total commitments for 2015 evaluate to zero – data error.")

    # Hop-4: compute share for the target category.
    operating_usd = usd_amounts.get("operating leases")
    if operating_usd is None:
        raise ValueError("'operating leases' row missing for 2015 in DB.")

    percent = round((operating_usd / total_usd) * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    answer = compute_percentage_operating_leases_2015()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()