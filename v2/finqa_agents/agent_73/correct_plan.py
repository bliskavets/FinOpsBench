import argparse
from pathlib import Path

# Import high-level helper tools (abstractions over the DB)
from tools import get_total_employees, get_union_employee_count


def main(output_path: Path) -> None:
    """Compute the requested percentage using the provided tools.

    Question recap (for context):
        "As of January 31, 2009 what percentage of employees are members of
         International Brotherhood of Electrical Workers?"

    Logical steps (all executed below):
        1. Retrieve total head-count for ONEOK on 2009-01-31.
        2. Retrieve number of employees represented by IBEW on that date.
        3. Compute (union / total) * 100 and round to nearest whole number.
    """
    company_name = "ONEOK"
    snapshot_date = "2009-01-31"
    union_name = "International Brotherhood of Electrical Workers"

    # Step 1 – total employees at snapshot
    total_employees = get_total_employees(company_name, snapshot_date)

    # Step 2 – employees represented by the requested union
    union_employees = get_union_employee_count(company_name, union_name, snapshot_date)

    # Step 3 – calculate percentage (rounded) and format with "%"
    percentage = round((union_employees / total_employees) * 100)
    answer = f"{percentage}%"

    # Persist answer so that the evaluation harness can read it.
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer using DB tools.")
    parser.add_argument("--output", required=True, help="Path to file that will contain the answer.")
    args = parser.parse_args()

    main(Path(args.output))
