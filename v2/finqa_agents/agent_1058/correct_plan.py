import argparse

from tools import (
    get_total_contractual_obligations,
    get_contractual_obligations_due_after_2023,
)

"""correct_plan.py
~~~~~~~~~~~~~~~~~~~
Deterministic reference implementation that answers the question:

    "What percent of payments are deferred until after 2023?"

Only the public tools defined in *tools.py* are used – mirroring the
constraints an autonomous agent will face.  The percentage is calculated as:

        (obligations_due_after_2023 / total_obligations) * 100

The result is rounded to two decimal places and written as a string with the
percent sign, e.g. "40.31%".
"""


def main() -> str:
    """Return the requested percentage as a human-readable string."""

    total = get_total_contractual_obligations()  # in millions USD
    deferred = get_contractual_obligations_due_after_2023()  # in millions USD

    if total == 0:
        raise ZeroDivisionError("Total contractual obligations is zero – cannot compute percentage.")

    pct = round((deferred / total) * 100, 2)
    return f"{pct}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent of payments deferred until after 2023.")
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
