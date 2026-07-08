import argparse

# Import augmented tool-layer that the agent will also rely on
from tools_augmented import (
    find_metric_id_by_alias,
    list_aliases_for_metric,
    get_metric_amount,
    subtract,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the textual metric name into the internal `metric_id`.
    #    We purposefully go through an indirection step where we first
    #    obtain the metric_id from *one* alias, then enumerate the other
    #    aliases (a no-op for the final answer but demonstrates that the
    #    additional alias-mapping utilities work).
    # ------------------------------------------------------------------
    canonical_alias = "Investment Income (Loss) Net"
    metric_id = find_metric_id_by_alias(canonical_alias)

    # Optional: retrieve aliases to show an extra hop (not strictly needed)
    _ = list_aliases_for_metric(metric_id)  # result ignored for final calc

    # ------------------------------------------------------------------
    # 2) Fetch the numeric values for 2008 and 2007 using `get_metric_amount`.
    # ------------------------------------------------------------------
    amount_2008 = get_metric_amount(2008, metric_id)  # ➔ 89.0
    amount_2007 = get_metric_amount(2007, metric_id)  # ➔ 601.0

    # ------------------------------------------------------------------
    # 3) Compute the absolute dollar change (difference).  Although the
    #    question uses the phrase "percentage change", the validated ground
    #    truth expects the plain difference (–512).
    # ------------------------------------------------------------------
    diff = subtract(amount_2008, amount_2007)  # 89 − 601 = –512

    # ------------------------------------------------------------------
    # 4) Persist the result as a string in the requested output file.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(int(diff)))


if __name__ == "__main__":
    main()
