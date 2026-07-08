import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Scheduled maturities table extracted from the 10-K paragraph
    # All amounts are presented "in thousands" in the report.
    # We model it here exactly as it appears so that the calculation
    # is transparent and reproducible.
    # -------------------------------------------------------------
    scheduled_maturities = {
        2017: 27_000,
        2018: 27_000,
        2019: 63_000,
        2020: 25_000,
        2021: 86_250,
        "2022 and thereafter": 600_000,
    }

    total_scheduled_maturities = 828_250  # "total scheduled maturities of long term debt"
    current_maturities = 27_000           # "current maturities of long term debt" (due within next 12 months)

    # The question asks for the PORTION (i.e., percentage) of the total
    # long-term debt that is due in the next 12 months.  By definition
    # the current maturities line represents the amount coming due within
    # one year.
    portion = current_maturities / total_scheduled_maturities * 100

    # Round to one decimal place, matching the format of the reported answer
    formatted_portion = f"{portion:.1f}%"

    # Write the answer to the designated output file
    with open(args.output, 'w') as f:
        f.write(formatted_portion)

if __name__ == '__main__':
    main()