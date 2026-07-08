import argparse
from pathlib import Path

from tools_augmented import (
    list_oci_components_for_year,
    get_component_oci_value,
    compute_total_oci_for_year,
    compute_difference,
    compute_percentage_change,
)

def gather_total_for_year(year: int) -> float:
    """Demonstrates a *two-hop* path to obtain a fiscal year’s total OCI.

    1. Ask which components exist for the year.
    2. Individually fetch each component’s value and sum them.

    Although a helper `compute_total_oci_for_year` exists, we purposefully
    reconstruct the total manually to add another reasoning hop.  This proves
    that an agent could take either path and still arrive at the same figure.
    """
    components = list_oci_components_for_year(year)
    total = 0.0
    for comp in components:
        total += get_component_oci_value(year, comp)
    # As a sanity-check, confirm parity with the helper (not strictly needed).
    helper_total = compute_total_oci_for_year(year)
    assert abs(total - helper_total) < 1e-6, "Manual summation disagrees with helper function!"
    return total


def main(output_path: str):
    # 1. Collect the total accumulated OCI for each fiscal year of interest.
    total_2005 = gather_total_for_year(2005)
    total_2006 = gather_total_for_year(2006)

    # 2. Optionally compute the raw difference (additional hop)
    _ = compute_difference(total_2006, total_2005)

    # 3. Compute and format the percentage change.
    answer = compute_percentage_change(total_2005, total_2006)

    # 4. Persist the answer.
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – derive percentage change in accumulated OCI between 2005 and 2006."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
