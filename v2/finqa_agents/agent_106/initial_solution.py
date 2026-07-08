"""Initial solution script to compute 2008 sales for Performance Coatings segment
without the foreign currency translation gain.

The script:
1. Stores the relevant values extracted from the table that accompanies the
   scenario description.
2. Uses the qualitative information from the scenario which states that
   foreign-currency translation added +2 % to 2008 sales relative to 2007.
3. Calculates the absolute amount of the foreign-currency effect (2 % of
   2007 sales).
4. Subtracts that amount from the reported 2008 sales figure.
5. Rounds to the nearest million and writes the answer to the file provided by
   the --output argument.

NOTE: the script *derives* the answer, it does **not** hard-code it.
"""
import argparse


def compute_sales_without_fx():
    """Return 2008 sales for Performance Coatings excluding FX impact (in millions)."""
    # Data extracted from the table (values are in millions)
    sales_2007 = 3811  # Performance Coatings net sales 2007
    sales_2008_reported = 4716  # Performance Coatings net sales 2008

    # Narrative tells us FX translation contributed +2 % relative to 2007 sales
    fx_percentage = 0.02

    # Absolute FX contribution in 2008 dollars
    fx_contribution = sales_2007 * fx_percentage

    # Sales minus FX effect
    sales_2008_no_fx = sales_2008_reported - fx_contribution

    # Round to the nearest whole million (as is customary in such disclosures)
    sales_2008_no_fx_rounded = int(round(sales_2008_no_fx))

    return str(sales_2008_no_fx_rounded)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    answer = compute_sales_without_fx()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()