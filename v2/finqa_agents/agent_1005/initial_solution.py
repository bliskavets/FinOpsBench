import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the scenario's disclosure table (amounts in thousands)
    future_minimum_lease_payments = {
        2004: 31739,
        2005: 14554,
        2006: 18262,
        2007: 18754,
        2008: 22606,
        "years_thereafter": 366514,
        "total": 472429,
    }

    next_12_months_payment = future_minimum_lease_payments[2004]
    total_future_payments = future_minimum_lease_payments["total"]

    portion = (next_12_months_payment / total_future_payments) * 100  # percentage

    # Round to one decimal place as presented in the financial statements
    portion_rounded = round(portion, 1)

    with open(args.output, "w") as f:
        f.write(f"{portion_rounded}%")


if __name__ == "__main__":
    main()