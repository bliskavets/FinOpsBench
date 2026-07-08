import argparse
from pathlib import Path

# Import the granular tools that operate on the augmented DB
from tools_augmented import (
    search_company,
    search_metric,
    get_statement_id,
    get_line_item_value,
    calculate_percentage_change,
)


def find_unique_id(search_fn, keyword, id_name: str):
    """Utility to fetch a single (unique) identifier using *search_fn*.
    Raises an error if zero or more than one results are returned so that the
    downstream logic is deterministic.
    """
    matches = search_fn(keyword)
    if not matches:
        raise ValueError(f"No {id_name} matches the keyword '{keyword}'.")
    # Narrow down to exact (case-insensitive) match if multiple candidates exist
    exact_matches = [m for m in matches if m[1].lower() == keyword.lower()]
    selected = exact_matches[0] if exact_matches else matches[0]
    return selected[0]  # return the *_id*


def main(output_path: Path):
    """Follow a multi-hop path through the augmented DB to compute the answer."""
    # ---------------------------------------------------------------------
    # Step 1. Locate the *company_id* for NBCUniversal Media, LLC
    # ---------------------------------------------------------------------
    company_keyword = "NBCUniversal"
    company_id = find_unique_id(search_company, company_keyword, "company")

    # ---------------------------------------------------------------------
    # Step 2. Locate the *metric_id* for the desired metric
    # ---------------------------------------------------------------------
    metric_keyword = "Comprehensive income attributable to NBCUniversal"
    metric_id = find_unique_id(search_metric, metric_keyword, "metric")

    # ---------------------------------------------------------------------
    # Step 3. Retrieve the numeric values for 2014 and 2015
    # ---------------------------------------------------------------------
    def value_for_year(year: int) -> float:
        stmt_id = get_statement_id(company_id, "Comprehensive Income", year)
        if stmt_id is None:
            raise ValueError(f"No Comprehensive Income statement for year {year}.")
        val = get_line_item_value(stmt_id, metric_id)
        if val is None:
            raise ValueError(f"Metric not found in statement for year {year}.")
        return val

    val_2014 = value_for_year(2014)
    val_2015 = value_for_year(2015)

    # ---------------------------------------------------------------------
    # Step 4. Compute percentage change and format per question spec
    # ---------------------------------------------------------------------
    pct_change = calculate_percentage_change(val_2015, val_2014, rounded=True)
    answer = f"{int(pct_change)}%"

    # ---------------------------------------------------------------------
    # Step 5. Persist result
    # ---------------------------------------------------------------------
    output_path.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required answer using augmented tools")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()
    main(Path(args.output))
