import argparse

# Data extracted from the table in the scenario description.
# We store the relevant line items and their numeric values (absolute amounts, in millions).
TABLE_VALUES = {
    "adjustments_related_to_aoci_for_afs_securities_and_defined_benefit_pension_and_opeb_plans": 1474,
    "add_back_of_basel_i_deductions": 1780,
}


def compute_decline_absent_adjustments(values: dict) -> int:
    """Sum the amounts that would have been absent; this equals the decline in Tier 1 capital.

    Args:
        values (dict): mapping of adjustment names to their numeric values.

    Returns:
        int: Total decline (in millions).
    """
    # The required decline is simply the sum of the two positive adjustments that bolstered Tier 1 capital.
    return sum(values.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    decline = compute_decline_absent_adjustments(TABLE_VALUES)

    with open(args.output, "w") as f:
        f.write(str(decline))


if __name__ == "__main__":
    main()
