import argparse
from pathlib import Path

# Import augmented toolset
from tools_augmented import (
    list_securities_by_classification,
    get_security_valuation,
    aggregate_valuations,
    percentage_change,
)

REPORT_DATE = "2009-01-30"  # ISO date consistent with the scenario


def main(output_path: str) -> None:
    """Compute the percentage change in HTM securities and write it.

    This revised implementation is **robust** to HTM securities that do **not**
    possess valuations for the target reporting date (a situation that now
    exists in the augmented DB).  Securities lacking either a *cost* **or**
    a *fair-value* entry on the specified date are skipped.
    """

    # 1. Identify all securities that are classified as HTM
    htm_securities = list_securities_by_classification("HTM")  # List[(id, name)]
    if not htm_securities:
        raise RuntimeError("No HTM securities found – cannot proceed.")

    # 2. Gather valuations – skip securities missing either basis on REPORT_DATE
    cost_values = []  # type: list[float]
    fair_values = []  # type: list[float]
    for sec_id, _name in htm_securities:
        try:
            cost = get_security_valuation(sec_id, REPORT_DATE, "cost")
            fair = get_security_valuation(sec_id, REPORT_DATE, "fair")
        except ValueError:
            # One (or both) valuations absent → ignore this security
            continue
        cost_values.append(cost)
        fair_values.append(fair)

    if not cost_values or not fair_values:
        raise RuntimeError(
            "No HTM securities contained *both* cost and fair valuations on the target date."
        )

    # 3. Aggregate the valuations across the retained HTM securities
    total_cost = aggregate_valuations(cost_values)
    total_fair = aggregate_valuations(fair_values)

    # 4. Compute the percentage change from cost → fair value
    pct = percentage_change(total_cost, total_fair)

    # 5. Format answer and persist
    answer = f"{pct:.1f}%"  # one decimal place + percent sign
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)
