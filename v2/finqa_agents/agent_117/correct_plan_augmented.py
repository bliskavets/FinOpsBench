import argparse

from tools_augmented import (
    search_company,
    get_cost_basis,
    get_latest_fair_value,
    compute_difference,
)

def compute_unrealized_gain_pre_tax(company_keyword: str) -> str:
    """Compute the unrealised *pre-tax* gain (in millions) for the company
    whose name contains *company_keyword*.

    Steps (uses several independent tools):
      1. `search_company`  – find matching companies and obtain their IDs.
      2. `get_cost_basis`  – retrieve historical acquisition cost.
      3. `get_latest_fair_value` – retrieve most recent fair value.
      4. `compute_difference` – subtract cost from fair value.

    The final answer is rounded to the nearest integer and returned as a
    string so it can be compared directly with the expected solution format.
    """
    matches = search_company(company_keyword)
    if not matches:
        raise ValueError(f"No company matching '{company_keyword}' found.")

    # In the context, there should be a single relevant match; choose the first
    company_id, _company_name = matches[0]

    cost_basis = get_cost_basis(company_id)
    latest_fair_value = get_latest_fair_value(company_id)

    gain_pre_tax = compute_difference(latest_fair_value, cost_basis)

    # Format as integer-like string (e.g., 12.0 -> "12")
    return str(int(round(gain_pre_tax)))


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) computing the answer via tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_unrealized_gain_pre_tax("bolsa mexicana de valores")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
