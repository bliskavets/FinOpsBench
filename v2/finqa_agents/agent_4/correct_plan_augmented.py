import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import high-level domain helpers (tools) that wrap the augmented DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_metrics_for_company,
    list_available_years,
    get_metric_value,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Deterministic, no-agent solution that chains the tools exactly the way an
# LLM agent is expected to.
# ---------------------------------------------------------------------------

def _select_company() -> str:
    """Return the unique company name that matches the scenario description."""
    # We know the narrative talks about *Entergy Louisiana*.  To simulate the
    # discovery step we purposefully go through the generic `search_companies`
    # helper instead of hard-coding the exact table value.
    matches = search_companies("entergy louisiana")
    if not matches:
        raise RuntimeError("No company found that matches keyword 'entergy louisiana'.")
    # In our synthetic DB the match list is deterministic and should contain a
    # single entry – nevertheless, guard for unexpected situations.
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous company keyword, got multiple hits: {matches}")
    return matches[0]


def _select_metric(company: str) -> str:
    """Pick the *NET_REV* metric for the chosen company, validating its presence."""
    metrics = list_metrics_for_company(company)
    if "NET_REV" not in metrics:
        raise RuntimeError(f"Metric 'NET_REV' not available for company {company}.")
    return "NET_REV"


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic plan for the augmented env")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Identify company
    company_name = _select_company()

    # 2. Identify metric code for net revenue
    metric_code = _select_metric(company_name)

    # 3. Ensure both years exist
    years = list_available_years(company_name, metric_code)
    if 2007 not in years or 2008 not in years:
        raise RuntimeError("Required years 2007 and 2008 are not simultaneously available.")

    # 4. Retrieve numeric figures
    rev_2007 = get_metric_value(company_name, 2007, metric_code)
    rev_2008 = get_metric_value(company_name, 2008, metric_code)

    # 5. Compute growth / decline rate (formatted to one decimal place)
    answer = compute_percentage_change(rev_2007, rev_2008, decimals=1)

    # 6. Persist
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
