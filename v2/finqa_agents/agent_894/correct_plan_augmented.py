import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    list_entergy_related_company_names,
    list_supported_fuel_types,
    get_company_capability_for_fuel,
    sum_values,
    calculate_percentage,
)


def compute_nuclear_portion_entergy() -> str:
    """Compute what percent of Entergy-system capability is nuclear using
    ONLY the high-level abstractions exposed in *tools_augmented*.

    Logical chain (multi-hop):
      1. Identify which companies belong to the Entergy system.
      2. Discover every fuel type recorded in the DB (includes distractors).
      3. For each Entergy company & each fuel type, pull MW capability.
         • Aggregate *all* fuel figures to obtain the company total.
         • Specifically pull the *nuclear* figure for the numerator.
      4. Accumulate totals across companies (grand totals).
      5. Convert aggregate ratio to a percentage string.
    """

    # Step 1 – relevant companies
    entergy_companies: List[str] = list_entergy_related_company_names()

    # Step 2 – universe of fuel types (not all apply to every company)
    all_fuels: List[str] = list_supported_fuel_types()

    grand_total_mw: List[float] = []  # store individual figures, sum later
    grand_nuclear_mw: List[float] = []

    # Step 3 – walk companies × fuels
    for comp in entergy_companies:
        company_total = 0.0
        company_nuclear = 0.0

        for fuel in all_fuels:
            mw = get_company_capability_for_fuel(comp, fuel)
            if mw == 0:
                # Skip fuels not present for this company
                continue

            company_total += mw
            if fuel == "nuclear":
                company_nuclear += mw

        # Collect for grand aggregation
        grand_total_mw.append(company_total)
        grand_nuclear_mw.append(company_nuclear)

    # Step 4 – aggregate via the dedicated utility tool
    total_mw = sum_values(grand_total_mw)
    total_nuc = sum_values(grand_nuclear_mw)

    # Step 5 – calculate percentage string
    return calculate_percentage(total_nuc, total_mw)


def main(output_path: str) -> None:
    answer = compute_nuclear_portion_entergy()
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented) for Entergy nuclear portion question")
    parser.add_argument("--output", required=True, help="File path where answer will be written")
    args = parser.parse_args()
    main(args.output)
