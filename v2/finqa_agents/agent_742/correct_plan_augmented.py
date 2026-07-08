import argparse
from tools_augmented import (
    list_business_units,
    get_vehicle_count_for_unit,
    compute_ratio,
)

"""correct_plan_augmented.py
-------------------------------------------------
Deterministically computes the answer to the question:
    "What is the ratio of the number of vehicles for the residential line of
    business to large-container?"

It relies exclusively on the high-level helper functions exposed in
``tools_augmented.py`` and purposefully performs the calculation via several
hops to reflect how an autonomous agent might need to reason:

1. Discover all business units.
2. For every unit, obtain the vehicle counts for the two required fleet lines.
3. Aggregate the counts across units (summing them up).
4. Compute the desired ratio, rounded to two decimal places.
"""


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute residential-to-large-container vehicle ratio using the "
            "augmented tool set."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file for the answer."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Enumerate all business units (multi-hop step 1)
    # ------------------------------------------------------------------
    units = list_business_units()
    if not units:
        raise RuntimeError("No business units returned by the database – cannot continue.")

    # ------------------------------------------------------------------
    # 2. Retrieve vehicle counts for every relevant line within each unit
    #    (multi-hop step 2)
    # ------------------------------------------------------------------
    total_residential = 0
    total_large_container = 0

    for unit in units:
        # Residential vehicles for this unit
        res_count = get_vehicle_count_for_unit(unit, "residential") or 0
        total_residential += res_count

        # Large-container vehicles for this unit
        large_count = get_vehicle_count_for_unit(unit, "large-container") or 0
        total_large_container += large_count

    # Basic sanity check
    if total_large_container == 0:
        raise ZeroDivisionError(
            "Total number of large-container vehicles is zero – cannot compute ratio."
        )

    # ------------------------------------------------------------------
    # 3. Compute the requested ratio (multi-hop step 3)
    # ------------------------------------------------------------------
    ratio = compute_ratio(total_residential, total_large_container, round_to=2)

    # ------------------------------------------------------------------
    # 4. Persist the result exactly as required (plain string, no extra WS)
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()