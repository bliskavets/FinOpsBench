import argparse

from tools import fetch_sites_built, total_sites_built


def compute_international_share(year: int) -> str:
    """Compute the percentage share of international sites for `year`."""
    # Hop 1 – obtain the international figure directly
    international_sites = fetch_sites_built(year, "international")

    # Hop 2 – obtain the overall total via an aggregate helper
    total_sites = total_sites_built(year)

    if total_sites == 0:
        raise ValueError("Total number of sites cannot be zero – check data integrity.")

    share = international_sites / total_sites * 100
    # The 10-K rounds to one decimal place (e.g., 87.9%)
    return f"{round(share, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate the share of international site growth for 2010.")
    parser.add_argument("--output", required=True, help="File path to write the answer string to.")
    args = parser.parse_args()

    answer = compute_international_share(2010)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()