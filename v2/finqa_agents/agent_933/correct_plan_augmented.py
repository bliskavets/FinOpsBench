import argparse

from tools_augmented import (
    get_facility_breakdown,
    sum_floor_space,
    get_overall_floor_space,
)


def main(output_path: str):
    """Compute the percentage of total 2013 floor space that belongs to the
    Aeronautics business segment **using only the abstractions available in
    tools_augmented.py**.

    The solution deliberately walks through multiple tool invocations to mimic
    a realistic multi-hop reasoning chain that an agent would need to discover.
    """

    fiscal_year = 2013  # the year referenced in the scenario description

    # ------------------------------------------------------------------
    # Step 1 – retrieve the facility-type breakdown for Aeronautics (2013)
    # ------------------------------------------------------------------
    aero_breakdown = get_facility_breakdown("aeronautics", fiscal_year)
    # aero_breakdown is a dict like {"owned": 5.8, "leased": 2.7, "gov_owned": 14.2}

    # ------------------------------------------------------------------
    # Step 2 – sum the three facility-type buckets to obtain Aeronautics total
    #           (in millions of square feet)
    # ------------------------------------------------------------------
    aeronautics_total = sum_floor_space(list(aero_breakdown.values()))

    # ------------------------------------------------------------------
    # Step 3 – get the *overall* floor space across **all** segments for 2013
    # ------------------------------------------------------------------
    overall_total = get_overall_floor_space(fiscal_year)

    # ------------------------------------------------------------------
    # Step 4 – calculate the percentage; round to nearest whole number to match
    #          the expected reporting convention (result is 30 %)
    # ------------------------------------------------------------------
    percentage = aeronautics_total / overall_total * 100.0
    rounded = round(percentage)
    answer = f"{rounded}%"

    # ------------------------------------------------------------------
    # Step 5 – write the answer to the designated file
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct augmented plan for Aeronautics floor-space percentage question.",
    )
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
