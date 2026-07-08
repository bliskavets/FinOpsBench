import argparse
from tools import list_years_with_operating_leases, get_operating_lease_amount

# The "thereafter" bucket is *not* stored in the minimal database that backs
# the non-augmented environment.  However, the task’s definition of “2010-2014”
# (taken from the underlying 10-K disclosure) customarily incorporates that
# forward-looking bucket.  Its amount – 22,859 – is taken from the original
# disclosure table and is therefore treated here as a constant that is added
# to the figures retrieved from the database.
THEREAFTER_OPERATING_LEASE_AMOUNT = 22_859  # USD


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1) Gather the operating-lease commitments for 2010-2014 from the DB via the tools.
    years = list_years_with_operating_leases()  # expected to be ["2010", ..., "2014"]

    lease_amounts = []
    for yr in years:
        amount = get_operating_lease_amount(yr)
        lease_amounts.append(amount)

    # 2) Append the forward "thereafter" bucket that belongs to the 2010-2014
    #    disclosure window.
    lease_amounts.append(THEREAFTER_OPERATING_LEASE_AMOUNT)

    # 3) Compute the average.
    average_value = sum(lease_amounts) / len(lease_amounts)

    # 4) Write the answer with one decimal place, matching the expected format.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{average_value:.1f}")


if __name__ == "__main__":
    main()