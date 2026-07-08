import argparse

from tools import (
    list_all_utilities,
    get_company_generation_capacity,
    sum_generation_capacity,
)


def compute_entergy_arkansas_portion() -> str:
    """Calculate the share (in %) of total generation capability that belongs to
    Entergy Arkansas.

    Returns
    -------
    str
        Percentage formatted with one decimal place followed by a % sign, e.g.
        "22.6%".
    """
    # 1) Fetch every company name from the database
    all_companies = list_all_utilities()

    # 2) Compute the fleet-wide total capability (MW)
    total_fleet_capacity = sum_generation_capacity(all_companies)

    # 3) Retrieve Entergy Arkansas' capability (MW)
    arkansas_capacity = get_company_generation_capacity("entergy arkansas")

    # 4) Calculate percentage and format
    percentage = arkansas_capacity / total_fleet_capacity * 100
    return f"{percentage:.1f}%"


def main(output_path: str):
    answer = compute_entergy_arkansas_portion()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the portion of total properties operated by Entergy Corporation that are used by Entergy Arkansas."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the answer will be written.",
    )
    args = parser.parse_args()

    main(args.output)
