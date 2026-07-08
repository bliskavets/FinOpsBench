import argparse

# Import the public tools designed for the synthetic environment
from tools import (
    fetch_refinery_capacity,
    fetch_all_refinery_capacities,
    sum_capacities,
    compute_percentage,
)


def main():
    """Derive the answer using only the exposed tools (no direct DB access)."""
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total crude-oil refining capacity located in Robinson, Illinois."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the final answer will be written."
    )
    args = parser.parse_args()

    # --- Step 1: gather capacities for *all* refineries (multi-hop ❶) ---
    all_entries = fetch_all_refinery_capacities(year=2008)

    # --- Step 2: compute the grand total capacity (multi-hop ❷) ---
    total_capacity = sum_capacities(all_entries)

    # --- Step 3: isolate Robinson, Illinois capacity (multi-hop ❸) ---
    robinson_capacity = fetch_refinery_capacity("Robinson, Illinois", year=2008)

    # --- Step 4: convert the ratio into a nicely formatted percentage (multi-hop ❹) ---
    answer_str = compute_percentage(robinson_capacity, total_capacity, precision=1)

    # --- Output the answer ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()