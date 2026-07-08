import argparse
from tools_augmented import list_fiscal_years, quarterly_interest_component

def aggregate_yearly_interest_incurred(year: int) -> float:
    """Sum the four quarterly 'interest incurred' amounts for the given fiscal year."""
    quarters = quarterly_interest_component(year, "interest_incurred")  # returns [(q, amt), ...]
    return sum(amount for _q, amount in quarters)


def main():
    parser = argparse.ArgumentParser(description="Compute highest value of interest incurred for 2013-2015 (augmented db/tools)")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1. Discover all available fiscal years from the DB
    years_available = list_fiscal_years()  # e.g. [2016, 2015, 2014, 2013, 2012]

    # 2. Keep only the window 2013-2015 (inclusive)
    target_years = [y for y in years_available if 2013 <= y <= 2015]
    if not target_years:
        raise ValueError("No data found for years 2013–2015 in database")

    # 3. For each target year, aggregate the quarterly 'interest incurred'
    yearly_totals = [aggregate_yearly_interest_incurred(y) for y in target_years]

    # 4. Identify the highest total across the window
    highest_value = max(yearly_totals)

    # 5. Persist the answer as a plain string (exact match expected)
    with open(args.output, "w") as f:
        f.write(str(highest_value))

if __name__ == "__main__":
    main()