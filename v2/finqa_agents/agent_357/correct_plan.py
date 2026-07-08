import argparse
import os

# Import the tools that wrap database access
import tools


def main():
    parser = argparse.ArgumentParser(description="Compute the change in non-performing TDR loans between 2012 and 2013")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    parser.add_argument("--db_path", default="synthetic_finance.db", help="Path to the SQLite DB (default: synthetic_finance.db)")
    args = parser.parse_args()

    # Point the tools module to the correct database file (allows the test
    # harness to override the location).
    if args.db_path:
        tools.set_db_path(args.db_path)

    # ------------------------------------------------------------------
    # Step 1 – obtain the individual balances for the category
    # ------------------------------------------------------------------
    amt_2013 = tools.get_tdr_amount_for_category_and_year("nonperforming", 2013)
    amt_2012 = tools.get_tdr_amount_for_category_and_year("nonperforming", 2012)

    # ------------------------------------------------------------------
    # Step 2 – compute the absolute change between the two years
    # ------------------------------------------------------------------
    change_mn = abs(amt_2013 - amt_2012)

    # The values in the database are stored as precise floats but represent
    # whole-million figures, so we cast to int for the final presentation.
    answer = str(int(change_mn))

    # ------------------------------------------------------------------
    # Step 3 – write answer to requested output path
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
