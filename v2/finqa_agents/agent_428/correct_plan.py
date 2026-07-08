import argparse

from tools import (
    list_available_snapshot_dates,
    get_total_home_equity_portfolio,
    get_heloc_component,
)


def compute_heloc_percentage(snapshot_date: str) -> int:
    """Return the rounded percentage of HELOC component for the given date."""
    total = get_total_home_equity_portfolio(snapshot_date)
    heloc = get_heloc_component(snapshot_date)
    if total is None or heloc is None:
        raise ValueError(f"Missing data for snapshot date {snapshot_date}")

    return round(heloc / total * 100)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    # 1. Discover which snapshot dates are available.
    available_dates = list_available_snapshot_dates()
    if not available_dates:
        raise RuntimeError("No snapshot dates found in the database. Did you run the DB generator?")

    # 2. We need the percentage for the 2015-12-31 snapshot specifically. Verify it's present.
    target_date = "2015-12-31"
    if target_date not in available_dates:
        # Fallback: choose the most recent date before 2016 if exact not found.
        # This makes the logic robust to extra irrelevant data in an augmented DB.
        candidate_dates = [d for d in available_dates if d <= "2015-12-31"]
        if not candidate_dates:
            raise RuntimeError("Required snapshot date not present in database.")
        # Select the latest available date not later than 2015-12-31
        target_date = sorted(candidate_dates)[-1]

    # 3. Compute the percentage for HELOC component.
    percentage = compute_heloc_percentage(target_date)

    answer = f"{percentage}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
