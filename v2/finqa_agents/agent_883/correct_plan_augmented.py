import argparse

from tools_augmented import (
    get_metric_id,
    list_final_reports_for_year,
    get_metric_value,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Resolve the internal integer ID for our target metric.
    # --------------------------------------------------------------
    metric_name = "total_deposits"
    metric_id = get_metric_id(metric_name)

    # --------------------------------------------------------------
    # 2. Identify the *final* (audited) report for each fiscal year
    #    we are comparing – 2016 and 2017.
    # --------------------------------------------------------------
    report_2017_id = list_final_reports_for_year(2017)[0]
    report_2016_id = list_final_reports_for_year(2016)[0]

    # --------------------------------------------------------------
    # 3. Fetch the numeric amounts (in millions) for those (report, metric)
    #    pairs from the database.
    # --------------------------------------------------------------
    total_deposits_2017 = get_metric_value(report_2017_id, metric_id)
    total_deposits_2016 = get_metric_value(report_2016_id, metric_id)

    # --------------------------------------------------------------
    # 4. Convert the raw numbers into a percentage change string.
    # --------------------------------------------------------------
    answer = compute_percentage_change(new_value=total_deposits_2017, old_value=total_deposits_2016)

    # --------------------------------------------------------------
    # 5. Persist the answer so the evaluation harness can read it.
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
