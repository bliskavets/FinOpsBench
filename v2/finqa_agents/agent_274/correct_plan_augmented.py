import argparse
from typing import List

from tools_augmented import (
    list_all_contract_names,
    get_period_labels_for_contract,
    get_cost_components,
)


TARGET_KEYWORD = "Transportation Agreement"  # helps us pick the right contract


# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _identify_primary_contract() -> str:
    """Return the contract name that contains *TARGET_KEYWORD*.

    The augmented DB hosts several contracts; only one is relevant for the
    question.  We detect it in a data-driven manner instead of relying on a
    hard-coded constant so that the logic keeps working if the underlying
    name changes slightly (as long as it still contains the keyword).
    """
    for name in list_all_contract_names():
        if TARGET_KEYWORD in name:
            return name
    raise RuntimeError(
        f"No contract containing the keyword '{TARGET_KEYWORD}' was found in the DB."
    )


def _sum_cost_for_period(contract: str, period: str) -> int:
    """Aggregate *all* cost components (in thousands) for (contract, period)."""
    comps = get_cost_components(contract, period)
    return sum(comp["amount_thousands"] for comp in comps)


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage of total contractual costs that occur "
            "after 2022 (labelled 'thereafter') for the Long-Term "
            "Transportation Agreement, using only the exposed tools."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    # 1) Detect the relevant contract in a generic way
    contract = _identify_primary_contract()

    # 2) Retrieve every period label for that contract
    period_labels: List[str] = get_period_labels_for_contract(contract)

    # 3) Compute the aggregate costs (still expressed *in thousands*)
    total_cost_thousands = 0
    thereafter_cost_thousands = 0

    for label in period_labels:
        period_total = _sum_cost_for_period(contract, label)
        total_cost_thousands += period_total
        if label.lower() == "thereafter":
            thereafter_cost_thousands = period_total

    if thereafter_cost_thousands == 0:
        raise RuntimeError("Did not find the 'thereafter' bucket for the target contract – cannot continue.")

    # 4) Calculate the requested percentage
    percentage = thereafter_cost_thousands / total_cost_thousands * 100

    answer = f"{percentage:.2f}%"  # format with two decimal places

    # 5) Persist answer so the evaluation harness can verify it
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()