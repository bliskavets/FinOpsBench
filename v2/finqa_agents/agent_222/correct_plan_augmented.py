import argparse
from tools_augmented import (
    resolve_metric_alias,
    get_metric_id,
    get_yearly_metric,
    compute_percentage_change,
)


ALIAS_FOR_TARGET_METRIC = "risk free rate"  # deliberately use an alias, not the canonical name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the human-friendly alias to the canonical metric name
    # ------------------------------------------------------------------
    canonical_name = resolve_metric_alias(ALIAS_FOR_TARGET_METRIC)
    if canonical_name is None:
        raise RuntimeError(
            f"Could not resolve alias '{ALIAS_FOR_TARGET_METRIC}' to a metric name"
        )

    # ------------------------------------------------------------------
    # 2. Translate the canonical name to the internal metric_id key
    # ------------------------------------------------------------------
    metric_id = get_metric_id(canonical_name)

    # ------------------------------------------------------------------
    # 3. Retrieve the metric values for 2004 and 2005
    # ------------------------------------------------------------------
    value_2004 = get_yearly_metric(metric_id, 2004)
    value_2005 = get_yearly_metric(metric_id, 2005)

    # ------------------------------------------------------------------
    # 4. Compute the percentage growth from 2004 → 2005
    # ------------------------------------------------------------------
    growth_pct = compute_percentage_change(value_2004, value_2005)

    # The expected formatting keeps exactly one decimal place, e.g. "38.7%"
    answer = f"{growth_pct:.1f}%"

    # ------------------------------------------------------------------
    # 5. Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
