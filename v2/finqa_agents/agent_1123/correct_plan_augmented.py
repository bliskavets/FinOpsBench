import argparse
from typing import List

# Import the public tools from the augmented toolkit
from tools_augmented import (
    search_refineries,
    list_refinery_ids_by_year,
    get_capacity_by_refinery_id,
    sum_numbers,
    compute_percentage,
)


def main() -> None:
    """Derive the answer (percentage of 2008 capacity in Robinson, IL) using
    ONLY the exposed tools from *tools_augmented.py* – no direct DB access.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    target_year = 2008

    # ------------------------------------------------------------------
    # 1️⃣ Identify the refinery_id for Robinson, Illinois
    # ------------------------------------------------------------------
    robinson_candidates = search_refineries("Robinson")  # returns list of dicts
    if not robinson_candidates:
        raise RuntimeError("Could not locate refinery for Robinson, Illinois.")
    # The document refers to exactly one refinery in Robinson so we pick the first.
    robinson_id = robinson_candidates[0]["refinery_id"]

    # ------------------------------------------------------------------
    # 2️⃣ Gather the *full* set of refinery_ids that have capacity data for 2008
    # ------------------------------------------------------------------
    all_refinery_ids: List[int] = list_refinery_ids_by_year(target_year)
    if not all_refinery_ids:
        raise RuntimeError("No refinery capacity data found for year 2008.")

    # ------------------------------------------------------------------
    # 3️⃣ Retrieve individual capacities for every refinery in 2008
    # ------------------------------------------------------------------
    capacities: List[int] = []
    for rid in all_refinery_ids:
        cap = get_capacity_by_refinery_id(rid, target_year)
        capacities.append(cap)

    total_capacity = sum_numbers(capacities)

    # ------------------------------------------------------------------
    # 4️⃣ Retrieve Robinson's specific capacity for 2008
    # ------------------------------------------------------------------
    robinson_capacity = get_capacity_by_refinery_id(robinson_id, target_year)

    # ------------------------------------------------------------------
    # 5️⃣ Convert into percentage with one decimal place (e.g., "20.1%")
    # ------------------------------------------------------------------
    answer_str = compute_percentage(robinson_capacity, total_capacity, precision=1)

    # ------------------------------------------------------------------
    # 6️⃣ Persist the answer so that the autograder can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
