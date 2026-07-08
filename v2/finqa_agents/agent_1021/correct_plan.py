import argparse

from tools import (
    list_employee_categories,
    get_total_employees_for_category,
    get_grand_total_employee_count,
)


def compute_passenger_service_percentage() -> str:
    """Derive the required percentage using only the public tool interface."""
    # 1. Discover the exact spelling of the category via the catalogue tool.
    categories = list_employee_categories()

    # 2. Locate the category that refers to passenger service personnel.
    psp_category = None
    for cat in categories:
        if cat.lower() == "passenger service personnel":
            psp_category = cat
            break
    if psp_category is None:
        raise RuntimeError("Passenger service personnel category not found in database.")

    # 3. Retrieve the figures needed for the percentage calculation.
    psp_count = get_total_employees_for_category(psp_category)
    grand_total = get_grand_total_employee_count()

    # 4. Compute and format the answer (rounded to the nearest whole percent).
    percentage = round(psp_count / grand_total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the computed answer")
    args = parser.parse_args()

    answer = compute_passenger_service_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
