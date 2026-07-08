import argparse

from tools_augmented import (
    list_all_metric_codes,
    get_metric_id_by_code,
    fetch_yearly_value,
    compute_decrease,
)


TARGET_METRIC_CODE = "pension_expense_including_special_items"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the decrease in pension expense (including special items) between 2018 and 2019 "
        "using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # ---- Step 1: verify that the required metric exists in the DB ----
    # (This call is not strictly required for correctness but demonstrates a
    #  discovery‐style workflow that an agent might follow.)
    available_codes = list_all_metric_codes()
    if TARGET_METRIC_CODE not in available_codes:
        raise RuntimeError(
            f"Expected metric code '{TARGET_METRIC_CODE}' absent from DB. Available codes: {available_codes}"
        )

    # ---- Step 2: resolve the human-readable metric code to its internal ID ----
    metric_id = get_metric_id_by_code(TARGET_METRIC_CODE)

    # ---- Step 3: fetch the yearly values for 2018 and 2019 ----
    value_2018 = fetch_yearly_value(metric_id, 2018)
    value_2019 = fetch_yearly_value(metric_id, 2019)

    # ---- Step 4: compute the decrease (prior – later) ----
    decrease = compute_decrease(value_2018, value_2019)

    # ---- Step 5: output the result as a plain string ----
    with open(args.output, "w") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    main()