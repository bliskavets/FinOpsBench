import argparse
from tools import list_reported_years, interest_incurred_by_year

def main():
    parser = argparse.ArgumentParser(description="Compute highest interest incurred for 2013-2015 using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # 1. Get all years stored in DB
    years_available = list_reported_years()

    # 2. Focus on the target window 2013-2015 (inclusive)
    target_years = [y for y in years_available if 2013 <= y <= 2015]
    if not target_years:
        raise ValueError("No data found for years 2013-2015.")

    # 3. Gather interest incurred for those years
    values = [interest_incurred_by_year(y) for y in target_years]

    # 4. Compute the maximum value
    highest_value = max(values)

    # 5. Write answer as plain string (no formatting)
    with open(args.output, "w") as f:
        f.write(str(highest_value))

if __name__ == "__main__":
    main()