import argparse
from typing import List, Set

from tools_augmented import (
    list_all_states,
    get_location_ids_by_state,
    get_facility_type,
    get_bond_ids_by_location,
    get_metric_amount_for_bond,
)

# ----------------------------------------------------------------------------
# Helper / domain constants
# ----------------------------------------------------------------------------
#  Only these facility types are mentioned in the scenario narrative.  Any
#  other facility type (e.g. the noise "fulfilment hub") must be ignored.
RELEVANT_FACILITY_TYPES: Set[str] = {
    "distribution center",
    "store support center",
}


def gather_relevant_bond_ids() -> List[int]:
    """Return the list of *relevant* bond IDs as per the scenario description.

    The augmented DB purposefully contains an additional bond tied to a
    "fulfilment hub" facility.  The scenario, however, talks only about
    distribution centers and the store support center.  Therefore we first
    filter locations by their facility type and then fetch the bonds linked
    to those locations.
    """
    bond_ids: List[int] = []

    # Step 1 – iterate through every state present in the DB.
    for state in list_all_states():
        # Step 2 – for each state, collect its location IDs.
        for loc_id in get_location_ids_by_state(state):
            facility_type = get_facility_type(loc_id)
            if facility_type is None:
                continue  # should not happen, defensive guard

            # Step 3 – keep only the facility types explicitly referenced in
            # the scenario (distribution centers + store support center).
            if facility_type.lower() not in RELEVANT_FACILITY_TYPES:
                continue  # skip the distractor "fulfilment hub" etc.

            # Step 4 – add *all* bonds tied to this relevant location.
            bond_ids.extend(get_bond_ids_by_location(loc_id))

    return bond_ids


def compute_total_lost(bond_ids: List[int]) -> float:
    """Compute the aggregate difference (authorised - drawn) for the given bonds."""
    total = 0.0
    for b_id in bond_ids:
        authorised = get_metric_amount_for_bond(b_id, "authorized")
        drawn = get_metric_amount_for_bond(b_id, "drawn")
        # Defensive – skip if any metric is missing.
        if authorised is None or drawn is None:
            continue
        total += authorised - drawn
    return total


def main(output_path: str):
    # 1) Locate the bonds that matter for the question.
    relevant_bonds = gather_relevant_bond_ids()

    # 2) Compute the total amount lost (in millions of USD).
    total_lost = compute_total_lost(relevant_bonds)

    # 3) Format according to the evaluation expectations (nearest million).
    answer = f"$ {int(round(total_lost))} million"

    # 4) Persist so the harness can verify it.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the total amount lost from bond authorisation to drawn (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
