import argparse

# Import the augmented tool-set
from tools_augmented import (
    get_snapshot_id,
    get_all_component_amounts,
    add_numbers,
)


def compute_obligation_for_year(company: str, year: int) -> int:
    """Compute the total asset-retirement obligation (in millions) for a
    company at 31-Dec of *year* by pulling every component and summing them.
    """
    # 1️⃣ Identify the snapshot row first (the tool purposely hides the total)
    snapshot_id = get_snapshot_id(company, year)

    # 2️⃣ Retrieve the component breakdown (e.g. base, accretion, revision)
    components = get_all_component_amounts(snapshot_id)

    # 3️⃣ Aggregate the amounts to obtain the year-end total
    obligation = add_numbers(list(components.values()))
    return obligation


def main():
    parser = argparse.ArgumentParser(
        description="Compute the combined 2002 & 2003 year-end asset-retirement obligations (in millions) using the *augmented* tool-set."  # noqa: E501
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # Company relevant to the scenario
    company_name = "Marathon"

    # --- Step A: obtain each year's obligation ---
    obligation_2002 = compute_obligation_for_year(company_name, 2002)
    obligation_2003 = compute_obligation_for_year(company_name, 2003)

    # --- Step B: sum the two year-end figures ---
    total_obligation = add_numbers([obligation_2002, obligation_2003])

    # Output as plain string
    with open(args.output, "w") as f:
        f.write(str(total_obligation))


if __name__ == "__main__":
    main()
