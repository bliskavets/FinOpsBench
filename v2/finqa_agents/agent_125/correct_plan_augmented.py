import argparse
from tools_augmented import (
    find_component_id,
    get_oci_change,
    get_year_end_balance,
)


def compute_percentage(component_name: str, year: int) -> str:
    """Compute the percentage that the OCI change for *year* represents of the year-end balance."""
    cid = find_component_id(component_name)
    oci_change = get_oci_change(cid, year)
    year_end_balance = get_year_end_balance(cid, year)

    if year_end_balance == 0:
        raise ZeroDivisionError("Year-end balance is zero – cannot compute percentage.")

    pct = (oci_change / year_end_balance) * 100
    # Format to two decimals with trailing percent symbol exactly like the ground-truth
    return f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the requested percentage using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer text")
    args = parser.parse_args()

    answer = compute_percentage("accumulated other comprehensive income", 2007)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
