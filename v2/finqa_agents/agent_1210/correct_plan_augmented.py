import argparse
from tools_augmented import (
    list_all_period_names,
    list_obligation_types,
    get_obligation_amount,
    get_sublease_income,
)


def compute_percentage_offset() -> str:
    """Compute what % of rent obligations are covered by sub-lease income.

    The augmented DB scatters information across several tables.  For each
    period we:
        1. Discover which obligation types exist (noise included).
        2. Pick the obligation amount for the *rent* type only – other types
           are unrelated to the question and must be ignored.
        3. Fetch the sub-lease income for that period.
    After summing across all periods we determine the portion of obligations
    that will be offset by the aggregate sub-lease income.
    """
    periods = list_all_period_names()

    total_rent_obligations = 0.0
    total_sublease_income = 0.0

    for p in periods:
        # Step 1: enumerate obligation types – confirms presence of 'rent'
        obligation_types = list_obligation_types(p)
        if "rent" not in obligation_types:
            # In the synthetic data every period must contain a rent row.
            raise ValueError(f"Period {p} lacks rent obligation entry – DB inconsistent.")

        # Step 2: obtain rent obligation amount
        rent_amount = get_obligation_amount(p, "rent")
        total_rent_obligations += rent_amount

        # Step 3: obtain sub-lease income (stored as negative number)
        sublease_income = abs(get_sublease_income(p))
        total_sublease_income += sublease_income

    if total_rent_obligations == 0:
        raise ValueError("Total rent obligations are zero – cannot compute percentage.")

    portion = (total_sublease_income / total_rent_obligations) * 100
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate portion of rent obligations offset by sub-lease income using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage_offset()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
