import argparse

# Import the augmented toolset which provides abstracted access to the
# richer database.  We will purposefully use several different tools to
# demonstrate a multi-hop path to the answer (even though a shorter path
# would also work).
from tools_augmented import (
    list_available_metrics,
    get_exposure_for_rating,
    compute_rounded_ratio,
)


# ---------------------------------------------------------------------------
# Helper functions that represent the reasoning chain explicitly
# ---------------------------------------------------------------------------

def choose_metric() -> str:
    """Select the metric that corresponds to the disclosure wording.

    The narrative in Management’s Discussion & Analysis refers to
    "exposure net of all collateral", which in the augmented schema is
    stored under the metric name "net_exposure".  We verify that this
    metric exists by using the *list_available_metrics* tool (purely to
    add an extra hop).
    """
    metrics = list_available_metrics()  # TOOL CALL 1
    if "net_exposure" not in metrics:
        raise RuntimeError("Required metric 'net_exposure' not present in DB")
    return "net_exposure"


def fetch_required_exposures(metric: str) -> tuple[float, float]:
    """Retrieve the 2014 exposures for the two rating buckets needed."""
    exposure_aaa = get_exposure_for_rating(  # TOOL CALL 2
        "aaa/aaa to aa-/aa3", 2014, metric
    )
    exposure_a = get_exposure_for_rating(    # TOOL CALL 3
        "a+/a1 to a-/a3", 2014, metric
    )
    return exposure_aaa, exposure_a


def compute_target_ratio() -> str:
    """End-to-end computation of the requested ratio rounded to 1 dec."""
    metric = choose_metric()
    exp_aaa, exp_a = fetch_required_exposures(metric)
    ratio_str = compute_rounded_ratio(       # TOOL CALL 4
        numerator=exp_aaa, denominator=exp_a, decimals=1
    )
    return ratio_str


# ---------------------------------------------------------------------------
# CLI entry-point (required by the evaluation harness)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute ratio of 2014 net derivative receivable exposures between rating categories using augmented tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    answer = compute_target_ratio()

    # Persist the answer exactly as a plain string (e.g., "1.4")
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
