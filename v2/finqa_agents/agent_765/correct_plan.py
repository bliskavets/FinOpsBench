import argparse
from tools import (
    list_available_years,
    get_aircraft_fuel_expense,
    get_fuel_cost_share_of_operating_expenses,
    compute_total_operating_expenses,
)


def main(output_path: str):
    """Derive total operating expenses for the year 2017 using the available tools."""

    # 1) Discover which years are present (demonstrates multi-hop reasoning)
    available_years = list_available_years()
    if 2017 not in available_years:
        raise ValueError("Year 2017 not present in database – cannot continue.")

    # 2) Retrieve the two key figures for 2017 via separate tools
    fuel_expense_2017 = get_aircraft_fuel_expense(2017)  # USD millions
    fuel_share_pct_2017 = get_fuel_cost_share_of_operating_expenses(2017)  # percentage

    # 3) Compute total operating expenses using the domain formula tool
    total_oper_exp_2017 = compute_total_operating_expenses(
        fuel_expense_mil=fuel_expense_2017,
        fuel_share_pct=fuel_share_pct_2017,
    )

    # Round to the nearest whole million (typical financial statement presentation)
    total_oper_exp_rounded = int(round(total_oper_exp_2017))

    # 4) Output
    answer_str = f"{total_oper_exp_rounded}\n"  # keep newline for evaluator
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2017 total operating expenses using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
