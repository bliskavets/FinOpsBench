import argparse
import tools

def compute_loc_amount_for_facility(facility_name: str) -> int:
    """Compute the dollar amount (in millions) that may be issued as letters of credit
    for the specified credit facility.
    """
    capacity = tools.get_borrowing_capacity_millions(facility_name)  # in millions
    percentage = tools.get_loc_percentage(facility_name)             # integer percentage
    return capacity * percentage // 100


def main():
    parser = argparse.ArgumentParser(description="Compute answer using tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # 1. Discover all credit facilities available in the database via the dedicated tool.
    facilities = tools.list_credit_facilities()
    if not facilities:
        raise RuntimeError("No credit facilities found in the database – cannot proceed.")

    # 2. For this scenario we are interested in the facility that matures in August 2021.
    #    There is exactly one such facility in the synthetic DB. We identify it by name.
    target_name = None
    for name in facilities:
        if "2021" in name and "August" in name:
            target_name = name
            break

    # Fallback: if the name was not found by the pattern, but there is exactly one facility,
    # we use it (keeps the code generic so that it does not rely on hard-coding values).
    if target_name is None:
        if len(facilities) == 1:
            target_name = facilities[0]
        else:
            raise RuntimeError("Could not unambiguously identify the August 2021 credit facility.")

    # 3. Compute the LOC amount allowed for that facility.
    amount_millions = compute_loc_amount_for_facility(target_name)

    # 4. Persist the result as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(amount_millions))


if __name__ == "__main__":
    main()