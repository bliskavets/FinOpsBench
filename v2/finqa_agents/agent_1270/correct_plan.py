import argparse
from tools import (
    get_decommissioning_fair_value_difference,
    compute_percent_change,
    format_as_percent,
)


def main(output_path: str):
    """Derive the requested percentage change for Entergy Gulf States.

    The logic follows exactly the reasoning a human analyst would adopt:
        1. Fetch the 2001 unrealised gain / loss figure for the company.
        2. Fetch the 2002 figure for the same metric.
        3. Compute the percentage change from 2001 to 2002 using the helper
           supplied in tools.py.
        4. Format the numeric result as an integer percentage string.
    """

    company = "entergy gulf states"
    val_2001 = get_decommissioning_fair_value_difference(company, 2001)
    val_2002 = get_decommissioning_fair_value_difference(company, 2002)

    pct_change = compute_percent_change(val_2001, val_2002)
    answer = format_as_percent(pct_change, rounding=0)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the requested answer using the provided tools.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)
