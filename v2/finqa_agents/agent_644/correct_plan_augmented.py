import argparse

from tools_augmented import (
    get_country_ids_by_type,
    total_sites_for_countries,
)


def compute_intl_share(year: int) -> str:
    """Return the percentage of new  sites located outside the U.S. for a year."""
    # Hop-1: obtain country id lists for both categories
    domestic_ids = get_country_ids_by_type("domestic")
    international_ids = get_country_ids_by_type("international")

    # Hop-2: aggregate site counts per category
    domestic_total = total_sites_for_countries(year, domestic_ids)
    international_total = total_sites_for_countries(year, international_ids)

    # Hop-3: compute share
    grand_total = domestic_total + international_total
    if grand_total == 0:
        raise ValueError("Total sites cannot be zero – DB integrity error.")

    share = international_total / grand_total * 100
    return f"{round(share, 1)}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2010 share of international site acquisitions."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_intl_share(2010)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
