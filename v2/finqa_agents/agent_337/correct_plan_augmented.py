import argparse
from typing import List

# Import *augmented* tools that operate on the richer DB schema
from tools_augmented import (
    list_entities_by_category,
    get_latest_date_for_metric,
    get_metric_value,
)

# ---------------------------------------------------------------------------
# Helper functions (pure Python logic – no DB access directly)
# ---------------------------------------------------------------------------

def _pick_entity_by_substring(entities: List[str], needle: str) -> str:
    """Return the *first* entity whose name contains the `needle` substring.

    Parameters
    ----------
    entities : list[str]
        Candidate entity names.
    needle : str
        Case-insensitive substring we are looking for.
    """
    needle_lc = needle.lower()
    for name in entities:
        if needle_lc in name.lower():
            return name
    raise ValueError(f"No entity containing substring '{needle}' found in list {entities!r}")


def compute_pmi_vs_sp500_difference() -> str:
    """Return PMI – S&P 500 cumulative TSR difference for the latest year.

    Steps (multi-hop):
      1. Discover available *companies* and *indices* via dedicated tools.
      2. Select the concrete entity names we need ("PMI" & "S&P 500").
      3. Ask the DB which is the **latest** date for which PMI has a cumulative
         return entry (this abstracts away hard-coding 2017).
      4. Fetch the metric values for *both* entities at that date.
      5. Compute the difference and format.
    """
    # ---------------------------------------------------------------------
    # 1.–2. Identify entity names using category-based discovery tools
    # ---------------------------------------------------------------------
    companies = list_entities_by_category("Company")
    indices   = list_entities_by_category("Index")

    pmi_entity   = _pick_entity_by_substring(companies, "pmi")      # -> "PMI"
    sp500_entity = _pick_entity_by_substring(indices, "s&p 500")    # -> "S&P 500"

    # ---------------------------------------------------------------------
    # 3. Determine the latest date for which we have cumulative_return data
    # ---------------------------------------------------------------------
    latest_date = get_latest_date_for_metric(pmi_entity, metric_code="cumulative_return")

    # ---------------------------------------------------------------------
    # 4. Retrieve metric values via the high-level accessor
    # ---------------------------------------------------------------------
    pmi_value   = get_metric_value(pmi_entity, latest_date, metric_code="cumulative_return")
    sp500_value = get_metric_value(sp500_entity, latest_date, metric_code="cumulative_return")

    # ---------------------------------------------------------------------
    # 5. Compute & format the difference (PMI – S&P 500)
    # ---------------------------------------------------------------------
    diff = pmi_value - sp500_value
    diff_rounded = round(diff, 1)
    return f"{diff_rounded}%"


# ---------------------------------------------------------------------------
# CLI entry-point (the evaluation harness will call this script)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute PMI vs. S&P 500 TSR difference using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer string.")
    args = parser.parse_args()

    answer = compute_pmi_vs_sp500_difference()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()