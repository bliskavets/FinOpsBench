import argparse
from tools_augmented import (
    list_numeric_year_labels_between,
    get_category_identifier,
    get_obligation_amount,
    compute_range,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the mathematical range (max–min) of Devon Energy debt maturities for 2018–2020 using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # 1. Identify numeric year labels in the desired range (2018–2020).
    years = list_numeric_year_labels_between(2018, 2020)
    expected = {"2018", "2019", "2020"}
    if set(years) != expected:
        raise RuntimeError(f"Unexpected year list: {years}; expected exactly {sorted(expected)}")

    # 2. Resolve the internal category identifier for 'debt_maturity'.
    debt_cat_id = get_category_identifier("debt_maturity")

    # 3. Fetch obligation amounts (in millions) for each year under the selected category.
    amounts = [get_obligation_amount(year, debt_cat_id) for year in years]

    # 4. Compute the mathematical range.
    debt_range = compute_range(amounts)

    # 5. Output the result as a plain string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(debt_range))


if __name__ == "__main__":
    main()
