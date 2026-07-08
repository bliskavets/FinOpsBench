import argparse
from pathlib import Path

# Import the high-level abstractions (tools) that the agent will also use
from tools import (
    get_interest_expense_change,
    convert_millions_to_ten_thousand_units,
    DB_PATH,
)

def compute_answer() -> str:
    """Derive the required answer (interest expense change for 2009) as a string.

    Steps (mirrors how an efficient agent should reason):
        1. Use the domain-specific tool `get_interest_expense_change` to obtain
           the change in annual interest expense — expressed in *millions* of
           USD — for a 100 bp move in LIBOR during fiscal-year 2009.
        2. Transform that amount into the unit expected by the QA dataset
           (tens of thousands of dollars) via
           `convert_millions_to_ten_thousand_units`.
        3. Return the result as a string.
    """
    # 1️⃣ Retrieve the figure in millions of dollars
    expense_change_millions = get_interest_expense_change(year=2009, libor_move_bp=100)

    # 2️⃣ Convert to tens-of-thousands-of-dollars units (×100)
    answer_int = convert_millions_to_ten_thousand_units(expense_change_millions)

    # 3️⃣ Return as string (exact format expected by evaluator)
    return str(answer_int)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the high-level tools (ground-truth plan)."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # Sanity check: make sure the SQLite DB exists before calling the tools; if
    # not, inform the user. (In the typical evaluation pipeline, the DB is
    # generated beforehand.)
    if not Path(DB_PATH).exists():
        raise FileNotFoundError(
            f"Expected database not found at {DB_PATH}. Run synthetic_db_generator.py first."
        )

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
