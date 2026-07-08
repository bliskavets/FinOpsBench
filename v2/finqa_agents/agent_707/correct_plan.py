import argparse
from pathlib import Path

# Import the public tools created in step-3
from tools import (
    list_available_operating_lease_metrics,
    get_operating_lease_metric_amount,
    calculate_percentage_change,
)


def _detect_metric_name(candidates):
    """Among the available metric names, locate the one that corresponds to
    *minimum rental* – the target of our question.  The comparison is done in a
    case-insensitive manner and allows extra annotations such as “( a )”.
    """
    for name in candidates:
        if "minimum rental" in name.lower():
            return name
    raise ValueError("Could not find a metric that refers to 'minimum rental'.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % increase in minimum rental from 2006 to 2008 "
        "using the high-level tools that sit on top of the synthetic DB."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Discover the exact metric name present in the DB (robust to extra notes)
    metric_name = _detect_metric_name(list_available_operating_lease_metrics())

    # 2️⃣  Retrieve the amounts for the two comparison years
    amount_2006 = get_operating_lease_metric_amount(2006, metric_name)
    amount_2008 = get_operating_lease_metric_amount(2008, metric_name)

    # 3️⃣  Compute the percentage change (+ round to one decimal place)
    pct_change = calculate_percentage_change(amount_2006, amount_2008)

    # 4️⃣  Format the final answer exactly as expected (e.g., "42.4%")
    answer = f"{pct_change}%"

    # 5️⃣  Persist the answer so that the evaluation harness can read it
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()