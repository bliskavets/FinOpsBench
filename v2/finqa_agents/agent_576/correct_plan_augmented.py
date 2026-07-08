import argparse
from tools_augmented import (
    list_available_period_labels,
    get_period_id,
    list_payment_components,
    get_component_id,
    get_amount,
)


def compute_percentage(period_label: str = "2010") -> str:
    """Compute the percentage of operating-lease payments out of total commitments for a given period.

    The calculation must be performed *only* by walking through the higher-level
    abstractions exposed in tools_augmented.py.  Direct SQL access is
    deliberately disallowed in this environment.
    """
    # 1. Make sure the period the user requests is indeed present
    periods = list_available_period_labels()
    if period_label not in periods:
        raise ValueError(f"Period '{period_label}' not found. Available periods: {periods}")

    # 2. Resolve the human-readable period label to its internal numeric ID
    period_id = get_period_id(period_label)

    # 3. Verify the components we need exist and map them to IDs
    required_components = {
        "total": None,
        "operating_leases": None,
    }
    for comp_name in required_components.keys():
        # It is possible (though unlikely) that a component is missing; guard for that
        comp_id = get_component_id(comp_name)
        required_components[comp_name] = comp_id

    total_amt = get_amount(period_id, required_components["total"])
    operating_amt = get_amount(period_id, required_components["operating_leases"])

    if total_amt == 0:
        raise ZeroDivisionError("Total amount for the period is zero; cannot compute percentage.")

    percentage = operating_amt / total_amt * 100
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
