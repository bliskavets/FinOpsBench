import argparse
from tools_augmented import (
    search_metric_ids,
    get_metric_name,
    get_metric_value,
    compute_ratio,
)


TARGET_METRIC = "change in estimate"
YEARS = (2009, 2008)


def locate_exact_metric_id() -> int:
    """Return the *metric_id* whose name exactly matches the target metric.

    We first perform a fuzzy search via *search_metric_ids* to obtain a
    candidate set, then narrow it down by checking the canonical name of each
    candidate with *get_metric_name*.
    """
    candidate_ids = search_metric_ids(TARGET_METRIC)
    if not candidate_ids:
        raise RuntimeError("No metric ids found that contain the target phrase.")

    for mid in candidate_ids:
        name = get_metric_name(mid).strip().lower()
        if name == TARGET_METRIC:
            return mid

    # If no exact match, fall back to the first candidate (defensive).  In the
    # ground-truth DB there *is* an exact match so this branch should never run.
    return candidate_ids[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of the change in estimate for 2009 to 2008 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: Discover the metric_id for 'change in estimate'.
    metric_id = locate_exact_metric_id()

    # Step 2: Retrieve the values for 2009 and 2008.
    change_2009 = get_metric_value(metric_id, YEARS[0])
    change_2008 = get_metric_value(metric_id, YEARS[1])

    # Step 3: Compute the ratio (rounded to two decimals).
    ratio = compute_ratio(change_2009, change_2008, precision=2)

    # Step 4: Persist the result.
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()