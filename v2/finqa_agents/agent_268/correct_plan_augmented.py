import argparse

from tools_augmented import (
    list_segments,
    get_segment_id,
    get_metric_value,
    calculate_percentage,
)


def main(output_path: str):
    """Follow a multi-hop path—using only the public tools—to compute the
    percentage of 2012 Investment-Management transaction revenues relative to
    total net revenues.

    1. Discover available segments (demonstrates use of `list_segments`).
    2. Translate the chosen segment name to its internal `segment_id`.
    3. Fetch the 2012 *transaction_revenues* value via the low-level ID-based
       accessor.
    4. Fetch the 2012 *total_net_revenues* value the same way.
    5. Use the generic `calculate_percentage` math helper.
    6. Persist the result to the requested file.
    """

    # Step 1: discover segments and pick the target one
    segments = list_segments()
    target_segment_name = None
    for name in segments:
        if name.lower() == "investment management":
            target_segment_name = name
            break

    if target_segment_name is None:
        raise RuntimeError("Required segment 'Investment Management' not found in DB.")

    # Step 2: obtain numeric segment_id
    segment_id = get_segment_id(target_segment_name)

    # Years & metrics
    year = 2012
    metric_transaction = "transaction_revenues"
    metric_total_net = "total_net_revenues"

    # Step 3 & 4: fetch both metric values (in millions)
    transaction_rev = get_metric_value(segment_id, year, metric_transaction)
    total_net_rev = get_metric_value(segment_id, year, metric_total_net)

    # Step 5: compute percentage
    answer = calculate_percentage(transaction_rev, total_net_rev)

    # Step 6: write answer out
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented DB/tools).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
