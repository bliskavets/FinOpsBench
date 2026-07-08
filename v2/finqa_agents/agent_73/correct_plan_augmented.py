import argparse
from pathlib import Path

# Import high-level abstractions that sit on top of the augmented DB
from tools_augmented import (
    get_company_id,
    get_total_employees,
    get_union_id,
    get_union_employee_count,
)

def compute_percentage(part: int, whole: int) -> str:
    """Return rounded whole-number percentage formatted with a trailing '%'."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    return f"{round((part / whole) * 100)}%"


def main(output_path: Path) -> None:
    """Follow a multi-hop logical plan (company → union IDs → counts) to answer
    the question:
        "As of January 31, 2009 what percentage of employees are members of
        International Brotherhood of Electrical Workers?"
    The augmented *tools* API forces us to:
        1. Resolve textual company name to its internal *company_id*.
        2. Fetch the total employee head-count for that company/date.
        3. Resolve textual union name to its internal *union_id*.
        4. Fetch the union-specific head-count for that same date.
        5. Compute and persist the percentage.
    """
    company_name = "ONEOK"
    union_name = "International Brotherhood of Electrical Workers"
    snapshot_date = "2009-01-31"

    # Step 1 – map names to IDs used internally by the database.
    company_id = get_company_id(company_name)
    union_id = get_union_id(union_name)

    # Step 2 – retrieve head-count figures via IDs.
    total_employees = get_total_employees(company_id, snapshot_date)
    union_employees = get_union_employee_count(company_id, union_id, snapshot_date)

    # Step 3 – compute the sought percentage.
    answer = compute_percentage(union_employees, total_employees)

    # Persist answer for evaluation harness.
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    main(Path(args.output))
