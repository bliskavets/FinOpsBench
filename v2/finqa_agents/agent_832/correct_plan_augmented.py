import argparse

from tools_augmented import (
    list_metric_names,
    get_years_available_for_company,
    get_metric_value,
    get_baseline_investment,
    calculate_percentage_return,
)

COMPANY_NAME = "Edwards Lifesciences"
TARGET_METRIC = "cumulative_value"
TARGET_YEAR = 2016  # the question explicitly asks for the five-year end-point (2016)


def pick_metric() -> str:
    """Return the canonical metric name to use for the calculation.

    We query the DB for available metric names and ensure that *cumulative_value*
    exists (adds an extra indirection / hop for the agent).
    """
    metrics = list_metric_names()
    if TARGET_METRIC not in metrics:
        raise RuntimeError(
            f"Required metric '{TARGET_METRIC}' not found in database. Available: {metrics}"
        )
    return TARGET_METRIC


def fetch_final_value(company: str, year: int, metric: str) -> float:
    """Retrieve the *metric* value for *company* at *year* after verifying year availability."""
    years_available = get_years_available_for_company(company, metric)
    if year not in years_available:
        raise ValueError(
            f"Year {year} not present for {company!r} (available years: {years_available})"
        )
    return get_metric_value(company, year, metric)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Identify the correct metric to use (adds one tool call indirection).
    metric = pick_metric()

    # 2. Obtain baseline / initial investment value.
    initial_investment = get_baseline_investment()

    # 3. Retrieve the final cumulative dollar value for the chosen metric & year.
    final_value = fetch_final_value(COMPANY_NAME, TARGET_YEAR, metric)

    # 4. Translate dollar growth into a percentage cumulative return.
    pct_return = calculate_percentage_return(initial_investment, final_value)

    # 5. Format exactly as expected by the evaluation harness (e.g. "165%").
    answer = f"{int(pct_return)}%"

    # 6. Persist answer.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
