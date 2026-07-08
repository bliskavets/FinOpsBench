import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Maturity schedule extracted from the disclosure (amounts in thousands)
    maturity_schedule = {
        2007: 130_206,
        2008: 33_117,
        2009: 372_725,
        2010: 265_915,
        2011: 273_761,
        "thereafter": 1_261_265,
    }

    total_maturities_reported = 2_336_989  # also disclosed

    # Amount amortising AFTER 2011 corresponds to the "thereafter" bucket
    after_2011_amount = maturity_schedule["thereafter"]

    percentage = after_2011_amount / total_maturities_reported * 100

    # The filing rounds to one decimal place (54.0%)
    answer = f"{percentage:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
