import argparse
from tools import get_oci_change_for_component, get_year_end_balance


def compute_percentage(component_name: str) -> str:
    """Return the percentage of the 2007 year-end balance that the 2007 OCI change represents."""
    oci_change = get_oci_change_for_component(component_name)
    balance_2007 = get_year_end_balance(component_name, 2007)

    if balance_2007 == 0:
        raise ZeroDivisionError("Year-end balance for 2007 is zero; cannot compute percentage.")

    percent = (oci_change / balance_2007) * 100.0
    # round to two decimals and append percent sign as required by evaluation
    return f"{percent:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage("accumulated other comprehensive income")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
