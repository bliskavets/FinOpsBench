import argparse
from tools_augmented import (
    list_business_units,
    get_business_unit_details,
    get_metric_info,
    fetch_financial_fact,
    convert_to_usd,
    compute_ratio,
)


######################################################################
# Helper functions that perform multi-step discovery & retrieval     #
######################################################################

def identify_north_american_bu() -> int:
    """Search for the business-unit that corresponds to North American P&C.

    Strategy:
    1. Use a keyword search for "north american" to narrow down candidates;
    2. From the resulting list pick the one whose *name* starts with
       "Insurance" – this matches the canonical unit created in the DB
       generator.  If several match, select the first alphabetically.
    3. Return its unique *id*.
    """
    candidates = get_business_unit_details("north american")
    if not candidates:
        raise ValueError("No business unit containing 'north american' found.")

    # Prefer names that start with "Insurance "
    preferred = [row for row in candidates if row[1].lower().startswith("insurance")]
    pick = sorted(preferred or candidates, key=lambda r: r[1])[0]
    bu_id = pick[0]
    return bu_id


def find_metric_id(canonical_keyword: str) -> int:
    """Locate the metric id using a keyword search on its name."""
    matches = get_metric_info(canonical_keyword)
    if not matches:
        raise ValueError(f"Metric containing '{canonical_keyword}' not found.")
    # Take exact match if present; else first one.
    for m in matches:
        if m[1] == canonical_keyword:
            return m[0]
    return matches[0][0]


def get_usd_value(bu_id: int, metric_id: int, year: int) -> float:
    """Fetch *value_million* for the given identifiers, converting to USD if needed."""
    fact = fetch_financial_fact(bu_id, metric_id, year)
    value = fact["value_million"]
    currency = fact["currency"]
    return convert_to_usd(value, currency, year)


######################################################################
# Main orchestration                                                 #
######################################################################

def main(output_path: str):
    year = 2008

    # 1. Discover the proper business-unit ID.
    bu_id = identify_north_american_bu()

    # 2. Locate metric IDs for the two required metrics.
    cat_metric_id = find_metric_id("catastrophe_losses")
    ppd_metric_id = find_metric_id("prior_period_development")

    # 3. Retrieve the numeric values (already stored in millions) and make sure
    #    they are expressed in USD.
    catastrophe_losses = get_usd_value(bu_id, cat_metric_id, year)
    prior_period_dev   = get_usd_value(bu_id, ppd_metric_id, year)

    # 4. Compute the ratio rounded to two decimals.
    ratio = compute_ratio(prior_period_dev, catastrophe_losses, decimals=2)

    # 5. Persist the answer.
    with open(output_path, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the 2008 ratio of prior-period development to catastrophe losses for North American operations.")
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()
    main(args.output)