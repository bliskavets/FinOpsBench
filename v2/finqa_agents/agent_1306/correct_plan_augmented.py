import argparse

# Import augmented tool layer
from tools_augmented import (
    get_year_record,
    get_share_type_record,
    get_weighted_avg_shares,
)


def fetch_diluted_shares(year: int) -> float:
    """Helper to retrieve the *diluted* weighted-average share count for a year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2014)

    Returns
    -------
    float
        Shares outstanding in millions.
    """
    # 1) Look-up surrogate key for the fiscal year
    year_rec = get_year_record(year)
    if year_rec is None:
        raise ValueError(f"Year {year} not present in database")
    year_id = year_rec["id"]

    # 2) Look-up surrogate key for *diluted* share type (done only once and cached)
    share_type_rec = get_share_type_record("DILUTED")
    if share_type_rec is None:
        raise ValueError("Share-type code 'DILUTED' not found in database")
    share_type_id = share_type_rec["id"]

    # 3) Fact retrieval
    value = get_weighted_avg_shares(year_id, share_type_id)
    if value is None:
        raise ValueError(
            f"No diluted share data for year {year} (year_id={year_id}, share_type_id={share_type_id})"
        )
    return value


def compute_change(value_2013: float, value_2014: float) -> str:
    """Return the formatted change from 2013 → 2014 to one-decimal accuracy."""
    change = value_2014 - value_2013  # delta in millions
    return f"{change:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # Step A: gather the diluted share counts for 2013 and 2014 via multi-hop look-ups
    shares_2013 = fetch_diluted_shares(2013)
    shares_2014 = fetch_diluted_shares(2014)

    # Step B: compute the requested change
    answer = compute_change(shares_2013, shares_2014)

    # Step C: persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
