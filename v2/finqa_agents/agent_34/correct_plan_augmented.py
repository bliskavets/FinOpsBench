import argparse
from pathlib import Path

from tools_augmented import (
    get_company_id_by_name,
    get_company_id_by_alias,
    list_metric_types_for_company,
    get_metric_value,
    calculate_percentage_growth,
)


TARGET_COMPANY_LEGAL_NAME = "The Priceline Group Inc."
TARGET_COMPANY_ALIAS = "Priceline"  # fallback if the legal name is not matched
TARGET_METRIC_TYPE = "stock_index"
YEAR_START = 2014
YEAR_END = 2015


def resolve_company_id() -> int:
    """Return the internal company_id for the target company.

    We first try an exact legal-name match; if that fails we fall back to the
    known marketing alias.  An exception is raised should both attempts fail
    because it would imply the database is missing required ground-truth rows.
    """
    company_id = get_company_id_by_name(TARGET_COMPANY_LEGAL_NAME)
    if company_id is None:
        company_id = get_company_id_by_alias(TARGET_COMPANY_ALIAS)
    if company_id is None:
        raise ValueError(
            "Unable to locate company ID for either the legal name or alias: "
            f"{TARGET_COMPANY_LEGAL_NAME} / {TARGET_COMPANY_ALIAS}"
        )
    return company_id


def fetch_required_metric(company_id: int, year: int) -> float:
    """Fetch the stock_index metric for *company_id* and *year*.

    A defensive layer is added to make sure the metric exists and that the
    *stock_index* metric type is indeed listed for this company.
    """
    # Ensure the desired metric type is available for this company
    metric_types = list_metric_types_for_company(company_id)
    if TARGET_METRIC_TYPE not in metric_types:
        raise RuntimeError(
            f"Metric type '{TARGET_METRIC_TYPE}' not found for company_id={company_id}."
        )

    value = get_metric_value(company_id, year, TARGET_METRIC_TYPE)
    if value is None:
        raise ValueError(
            f"Missing {TARGET_METRIC_TYPE} data for company_id={company_id} year={year}."
        )
    return value


def compute_growth_str() -> str:
    """Orchestrate the multi-step retrieval and compute the formatted growth."""
    # 1️⃣  Identify the internal company ID.
    cid = resolve_company_id()

    # 2️⃣  Retrieve the metric values for both years.
    value_start = fetch_required_metric(cid, YEAR_START)
    value_end = fetch_required_metric(cid, YEAR_END)

    # 3️⃣  Calculate and format the percentage growth.
    growth_str = calculate_percentage_growth(value_start, value_end, decimals=1)
    return growth_str


def main(output_path: str):
    answer = compute_growth_str()
    Path(output_path).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute The Priceline Group Inc. percentage growth (2014→2015) using augmented toolset."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer will be written.",
    )
    args = parser.parse_args()
    main(args.output)
