import argparse

# Import discovery and accessor helpers from the *augmented* toolset
from tools_augmented import (
    list_categories,
    list_metrics_in_category,
    get_metric_value,
)

# ---------------------------------------------------------------------------
# INTERNAL CONSTANTS --------------------------------------------------------
# ---------------------------------------------------------------------------
# The narrative in the scenario explicitly states that all figures refer to
# the fiscal year ended **December 31 2013**.
TARGET_YEAR = 2013

# Canonical metric codes as created by the augmented DB generator
RISK_FREE_CODE = "weighted_avg_risk_free_rate"
DIVIDEND_CODE = "dividend_yield"
CAPITAL_CAT = "capital_assumptions"


def _assert_database_integrity() -> None:
    """Sanity-check that the augmented DB contains the expected artefacts.

    These checks are *not* strictly necessary to obtain the answer, but they
    guarantee that the synthetic environment was generated correctly.  The
    assertions will raise clear exceptions early on if anything is missing.
    """
    categories = list_categories()
    if CAPITAL_CAT not in categories:
        raise RuntimeError(f"Expected category '{CAPITAL_CAT}' not found in DB. Got: {categories}")

    metrics_in_capital = list_metrics_in_category(CAPITAL_CAT)
    for required in (RISK_FREE_CODE, DIVIDEND_CODE):
        if required not in metrics_in_capital:
            raise RuntimeError(
                f"Metric '{required}' missing from category '{CAPITAL_CAT}'. Available: {metrics_in_capital}"
            )


def compute_answer() -> str:
    """Return "yes" if the risk-free rate is greater than the dividend yield."""

    # 1️⃣  Make sure our synthetic DB contains what we expect.
    _assert_database_integrity()

    # 2️⃣  Retrieve the two numeric values (both expressed as percentages).
    risk_free_val = get_metric_value(RISK_FREE_CODE, TARGET_YEAR)
    dividend_val = get_metric_value(DIVIDEND_CODE, TARGET_YEAR)

    # 3️⃣  Basic validation that the DB returned something useful.
    if risk_free_val is None or dividend_val is None:
        raise RuntimeError(
            "Required metric data are missing for fiscal year " f"{TARGET_YEAR}."
        )

    # 4️⃣  Compare and translate to the expected "yes" / "no" answer.
    return "yes" if risk_free_val > dividend_val else "no"


def main(output_path: str) -> None:
    answer = compute_answer()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools to solve the finance QA task.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
