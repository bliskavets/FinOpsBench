import argparse
from tools_augmented import (
    list_all_repayment_schedules,  # not strictly necessary but demonstrates discovery
    get_schedule_id_by_name,
    get_repayment_amount_usd,
    convert_usd_to_thousands,
    calculate_change,
)


def main():
    """Derive the change in principal payments due in 2006 versus 2007.

    Steps (multi-hop):
    1. Discover available schedules (optional – for realism).
    2. Map the textual name "principal_repayments" to its internal schedule_id.
    3. Pull raw repayment amounts for 2006 and 2007 (stored in *USD*).
    4. Convert each amount from USD to thousands of dollars.
    5. Compute the arithmetic difference (2006 – 2007).
    6. Persist the answer to the --output path.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to store the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) (Optional) Introspect the DB – this call is not required for the
    #    computation but demonstrates a more realistic exploration path.
    # ------------------------------------------------------------------
    _all_schedules = list_all_repayment_schedules()  # noqa: F841  (unused variable)

    # ------------------------------------------------------------------
    # 2) Resolve the schedule name ➜ numeric ID.
    # ------------------------------------------------------------------
    schedule_id = get_schedule_id_by_name("principal_repayments")

    # ------------------------------------------------------------------
    # 3) Fetch repayment amounts for the two years (values are in USD).
    # ------------------------------------------------------------------
    amt_2006_usd = get_repayment_amount_usd(schedule_id, 2006)
    amt_2007_usd = get_repayment_amount_usd(schedule_id, 2007)

    # ------------------------------------------------------------------
    # 4) Convert the units to *thousands* to match the question.
    # ------------------------------------------------------------------
    amt_2006_k = convert_usd_to_thousands(amt_2006_usd)
    amt_2007_k = convert_usd_to_thousands(amt_2007_usd)

    # ------------------------------------------------------------------
    # 5) Compute the change (2006 – 2007) using the dedicated helper.
    # ------------------------------------------------------------------
    change_k = calculate_change(amt_2006_k, amt_2007_k)

    # ------------------------------------------------------------------
    # 6) Output
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change_k))


if __name__ == "__main__":
    main()