import argparse
from tools import get_liability_balance_for_year, list_available_balance_years


def compute_net_change(start_year: int, end_year: int) -> int:
    """Compute the net change between two year-end balances."""
    start_balance = get_liability_balance_for_year(start_year)
    end_balance = get_liability_balance_for_year(end_year)
    return end_balance - start_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Ensure the required years are available in the DB (demonstrates multi-hop usage).
    available_years = list_available_balance_years()
    if 2006 not in available_years or 2007 not in available_years:
        raise ValueError("Database does not contain the necessary years to answer the question.")

    net_change = compute_net_change(2006, 2007)

    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()