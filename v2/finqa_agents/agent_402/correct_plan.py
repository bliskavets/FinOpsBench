import argparse
from typing import List

# Import the abstractions (tools) that interact with the synthetic DB
from tools import (
    list_available_metrics,
    get_years_for_metric,
    get_metric_amount,
    compute_ratio,
)

def choose_metric(metrics: List[str]) -> str:
    """Pick the metric that corresponds to the narrative we are interested in.
    Heuristic: we expect a wording similar to the disclosure – i.e. the metric
    should contain the key words "changes", "assets", "liabilities", and
    "net". If several metrics fulfil this condition, take the first.
    """
    KEYWORDS = ["changes", "assets", "liabilities", "net"]
    for m in metrics:
        name_lower = m.lower()
        if all(k in name_lower for k in KEYWORDS):
            return m
    # Fall-back: if the heuristic fails, raise an error so the test fails loudly
    raise ValueError("Could not identify the desired metric from the list: " + str(metrics))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer must be written")
    args = parser.parse_args()

    # Step 1 – discover what metrics exist in the DB
    metrics_available = list_available_metrics()

    # Step 2 – select the metric of interest via a simple heuristic
    target_metric = choose_metric(metrics_available)

    # Step 3 – make sure both 2016 and 2015 values exist for that metric
    years = get_years_for_metric(target_metric)
    if 2016 not in years or 2015 not in years:
        raise ValueError(f"Metric '{target_metric}' is missing 2016 or 2015 data – found {years}")

    # Step 4 – retrieve the numeric amounts (in millions)
    amount_2016 = get_metric_amount(target_metric, 2016)
    amount_2015 = get_metric_amount(target_metric, 2015)

    # Step 5 – compute the desired ratio and round to two decimals
    ratio = compute_ratio(amount_2016, amount_2015, decimals=2)

    # Step 6 – write the answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()