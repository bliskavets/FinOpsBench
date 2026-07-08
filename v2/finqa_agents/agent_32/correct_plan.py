import argparse
from tools import (
    get_management_fee,
    get_leasing_fee,
    get_construction_development_fee,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    target_year = 2016

    # Retrieve each component fee (in millions) for 2016 via the exposed tools
    mgmt_fee = get_management_fee(target_year) or 0.0
    leasing_fee = get_leasing_fee(target_year) or 0.0
    construction_fee = get_construction_development_fee(target_year) or 0.0

    total_fee = mgmt_fee + leasing_fee + construction_fee

    with open(args.output, "w") as f:
        f.write(f"{total_fee:.1f}")


if __name__ == "__main__":
    main()