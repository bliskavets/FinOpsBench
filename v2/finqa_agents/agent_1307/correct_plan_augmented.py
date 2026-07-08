import argparse

# Import augmented toolkit
from tools_augmented import (
    find_property_ids_by_name,
    get_latest_interest_percent,
    get_valuation_by_type,
    convert_percent_to_fraction,
    convert_millions_to_dollars,
    multiply_values,
)


TARGET_PROPERTY_KEYWORD = "521 fifth avenue"  # case-insensitive substring search


def compute_company_share() -> int:
    """Compute SL Green’s share of the 521 Fifth Avenue acquisition value.

    Multi-hop reasoning chain (mirrors what an agent is expected to do):
        1. Locate property_id(s) whose name contains the keyword.
        2. Pick the first (unique) matching id.
        3. Fetch the most recent percentage interest acquired for that id.
        4. Fetch the consolidated-interest valuation for that id (millions USD).
        5. Convert percentage → fraction, millions → dollars.
        6. Multiply to obtain the dollar share; round to nearest whole dollar.
    """
    # Step-1: map human name → internal property_id
    property_ids = find_property_ids_by_name(TARGET_PROPERTY_KEYWORD)
    if not property_ids:
        raise ValueError("No property found matching keyword ‘%s’." % TARGET_PROPERTY_KEYWORD)
    if len(property_ids) > 1:
        # In the unlikely event of multiple matches, choose the first deterministically.
        property_ids.sort()
    property_id = property_ids[0]

    # Step-2/3: financial look-ups
    interest_percent = get_latest_interest_percent(property_id)
    valuation_millions = get_valuation_by_type(property_id, "consolidated_interest")

    # Step-4: numerical conversions
    interest_fraction = convert_percent_to_fraction(interest_percent)
    valuation_dollars = convert_millions_to_dollars(valuation_millions)

    # Step-5: final arithmetic
    share_dollars = multiply_values(interest_fraction, valuation_dollars)

    return int(round(share_dollars))


def main():
    parser = argparse.ArgumentParser(description="Correct augmented plan – compute company share for 521 Fifth Avenue acquisition.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = str(compute_company_share())

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
