import argparse

from tools_augmented import (
    TASK_RELEVANT_METRIC_NAME,
    resolve_metric_name,
    get_metric_value,
    compute_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in carrying amount from 2008 to 2009 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Resolve the task-relevant metric name to its internal id
    # ------------------------------------------------------------------
    metric_id = resolve_metric_name(TASK_RELEVANT_METRIC_NAME)
    if metric_id is None:
        raise RuntimeError("Unable to resolve metric name to an internal id. Check database setup.")

    # ------------------------------------------------------------------
    # Step-2  Fetch the yearly values (2009 and 2008) via the dedicated tool
    # ------------------------------------------------------------------
    value_2009 = get_metric_value(metric_id, 2009)
    value_2008 = get_metric_value(metric_id, 2008)

    # ------------------------------------------------------------------
    # Step-3  Compute the change using the arithmetic helper tool
    # ------------------------------------------------------------------
    change = compute_change(value_2009, value_2008)

    # ------------------------------------------------------------------
    # Step-4  Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()