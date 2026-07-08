import argparse
import re

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def extract_route_miles(text: str) -> int:
    """Return the integer that immediately precedes the phrase "route miles"."""
    match = re.search(r"(\d{2,})\s*route miles", text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find the number of route miles in the scenario text.")
    return int(match.group(1))


def extract_freight_revenue_millions(table_md: str, year: str = "2009") -> int:
    """Return *total freight revenues* for the requested year (units: millions).

    The markdown table is parsed line-by-line.  We locate the row that starts with
    "total freight revenues" (case-insensitive) and then pick the correct column
    based on the header ordering.
    """
    lines = [ln.strip() for ln in table_md.splitlines() if ln.strip()]

    # First find the header line to learn the column order.
    header_idx = next(i for i, ln in enumerate(lines) if ln.lower().startswith("|millions of dollars"))
    header_cols = [col.strip() for col in lines[header_idx].split("|") if col.strip()]

    # Build a mapping {col_name -> position_in_split}
    col_pos = {name: idx for idx, name in enumerate(header_cols)}
    if year not in col_pos:
        raise ValueError(f"Year '{year}' not present in table header.")

    # Locate the data row of interest.
    for ln in lines:
        if ln.lower().startswith("|total freight revenues"):
            parts = [p.strip() for p in ln.split("|") if p.strip()]
            raw_val = parts[col_pos[year]]  # value for requested year
            # Strip non-digit characters (handles commas / $ signs)
            clean_val = re.sub(r"[^0-9]", "", raw_val)
            return int(clean_val)

    raise ValueError("'total freight revenues' row not found in table.")


def compute_per_mile(revenue_millions: int, route_miles: int) -> int:
    """Return freight revenue per route mile (rounded to nearest integer)."""
    dollars = revenue_millions * 1_000_000
    return int(round(dollars / route_miles))


# -----------------------------------------------------------------------------
# Main script
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Scenario description (truncated to the portions needed for parsing).
    scenario_text = (
        "notes to the consolidated financial statements union pacific corporation "
        "we have 32094 route miles , linking pacific coast and gulf coast ports "
        "with the midwest and eastern united states gateways ."
    )

    # The markdown table exactly as provided in the prompt.
    table_md = (
        "|millions of dollars|2009|2008|2007|\n"
        "|-|-|-|-|\n"
        "|agricultural|$ 2666|$ 3174|$ 2605|\n"
        "|automotive|854|1344|1458|\n"
        "|chemicals|2102|2494|2287|\n"
        "|energy|3118|3810|3134|\n"
        "|industrial products|2147|3273|3077|\n"
        "|intermodal|2486|3023|2925|\n"
        "|total freight revenues|$ 13373|$ 17118|$ 15486|\n"
        "|other revenues|770|852|797|\n"
        "|total operating revenues|$ 14143|$ 17970|$ 16283|"
    )

    # ---------------------------------------------------------------------
    # Extract data & compute answer
    # ---------------------------------------------------------------------
    miles = extract_route_miles(scenario_text)
    freight_rev_mil = extract_freight_revenue_millions(table_md, "2009")
    answer = compute_per_mile(freight_rev_mil, miles)

    # Persist answer
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
