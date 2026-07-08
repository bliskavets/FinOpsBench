import argparse


def compute_percentage():
    """Compute percentage of total aggregate contractual obligations that is composed of purchase obligations"""
    # Values extracted from the scenario's contractual obligations table (in millions of dollars)
    contractual_obligations = {
        "long_term_debt": 261.0,
        "fixed_rate_interest": 22.4,
        "operating_leases": 30.2,
        "purchase_obligations": 45.5,
    }

    total = 359.1  # Total aggregate contractual obligations

    purchase_obligations = contractual_obligations["purchase_obligations"]

    percentage = (purchase_obligations / total) * 100.0
    # Round to the nearest whole number as presented in the report (13%)
    rounded_percentage = round(percentage)

    return f"{rounded_percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = compute_percentage()

    with open(args.output, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()
