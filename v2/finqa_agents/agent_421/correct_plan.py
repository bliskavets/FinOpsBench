import argparse
from tools import get_interest_payment, list_interest_payment_years


def project_2011_interest():
    """Fetch 2009 & 2010 interest payments via tools and project 2011 value."""
    # Ensure the required years actually exist (illustrates a multi-hop path: discovery → retrieval → calculation)
    years_available = list_interest_payment_years()
    if 2009 not in years_available or 2010 not in years_available:
        raise ValueError("Necessary historical years are missing from the database.")

    payment_2009 = get_interest_payment(2009)
    payment_2010 = get_interest_payment(2010)

    # Rate of change from 2009 → 2010
    rate_change = (payment_2010 - payment_2009) / payment_2009
    projected_2011 = payment_2010 * (1 + rate_change)

    # One decimal place as in reference answer
    return round(projected_2011, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = project_2011_interest()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()