import argparse
from tools_augmented import (
    list_departments,
    get_department_id,
    list_expense_categories,
    get_category_id,
    list_years_with_expense,
    sum_expense_for_year,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
------------------------------------------------
Derive the growth rate in Research & Development (R&D) expenses
from fiscal-year 2012 to fiscal-year 2013 **using the augmented
set of tools**.

Logical plan (multi-hop):
1. Discover what departments exist               → list_departments()
2. Obtain the id for the "Research and Development" department
                                                 → get_department_id()
3. Discover available expense categories         → list_expense_categories()
4. Obtain the id for the "Total" expense category→ get_category_id()
5. Check which fiscal years have data for that
   dept/category                                  → list_years_with_expense()
6. Aggregate quarterly expenses into yearly
   totals for 2012 & 2013                        → sum_expense_for_year()
7. Compute the % change (2012 → 2013)            → compute_percentage_change()
8. Write the formatted answer string to --output
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute R&D expense growth rate (2012→2013) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: discover departments and verify R&D exists
    departments = list_departments()
    target_dept_name = "Research and Development"
    if target_dept_name not in departments:
        raise RuntimeError(f"Department '{target_dept_name}' not present in DB.")

    # Step 2: fetch department id
    dept_id = get_department_id(target_dept_name)

    # Step 3 & 4: obtain category id for the department TOTAL
    categories = list_expense_categories()
    target_cat_name = "Total"
    if target_cat_name not in categories:
        raise RuntimeError("Category 'Total' not present in DB.")
    cat_id = get_category_id(target_cat_name)

    # Step 5: ensure the years of interest exist
    years_available = list_years_with_expense(dept_id, cat_id)
    for required_year in (2012, 2013):
        if required_year not in years_available:
            raise RuntimeError(f"Year {required_year} missing for R&D total expense.")

    # Step 6: aggregate yearly totals from quarterly data
    expense_2012 = sum_expense_for_year(2012, dept_id, cat_id)
    expense_2013 = sum_expense_for_year(2013, dept_id, cat_id)

    # Step 7: compute growth rate
    growth_str = compute_percentage_change(expense_2012, expense_2013)

    # Step 8: output
    with open(args.output, "w") as f:
        f.write(growth_str)


if __name__ == "__main__":
    main()
