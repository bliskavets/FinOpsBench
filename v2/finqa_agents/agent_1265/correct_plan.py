import argparse
from pathlib import Path
from tools import (
    get_state_local_tax_percentages,
    get_healthcare_trend_rates,
)


def compute_average_state_local_taxes() -> float:
    """Compute the arithmetic mean (in percentage points) of the three yearly
    state & local income-tax percentages stored in the DB.
    Returns
    -------
    float
        The average percentage across all available years.
    """
    percentages_by_year = get_state_local_tax_percentages()  # {year: pct}
    if not percentages_by_year:
        raise RuntimeError("No state/local tax data found in DB.")

    avg_pct = sum(percentages_by_year.values()) / len(percentages_by_year)
    return avg_pct


def compute_answer() -> str:
    """Derive the final answer (in millions) following the multi-hop logic
    encoded in the initial deterministic solution:

    1. Fetch the three yearly state & local tax percentages.
    2. Average them.
    3. Fetch the old/new health-care cost trend rates.
    4. Divide the average from (2) by the *delta* between new and old rates.
    5. Round to one decimal place and return as a string.
    """
    avg_pct = compute_average_state_local_taxes()

    old_rate, new_rate = get_healthcare_trend_rates()
    delta_rate = new_rate - old_rate
    if delta_rate == 0:
        raise ZeroDivisionError("Health-care trend delta is zero; cannot divide.")

    result_millions = avg_pct / delta_rate

    # Round to one decimal as per the expected answer format.
    return f"{round(result_millions, 1)}"


def main():
    parser = argparse.ArgumentParser(description="Correct plan using DB tools to compute the answer.")
    parser.add_argument("--output", required=True, help="Destination file to write the final answer.")
    args = parser.parse_args()

    answer = compute_answer()

    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
