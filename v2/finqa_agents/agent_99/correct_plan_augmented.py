import argparse

from tools_augmented import (
    list_all_companies,
    get_first_recorded_close_price,
    get_last_recorded_close_price,
    compute_percentage_return,
)

# -----------------------------------------------------------------------------
# Helper logic (runs *inside* the correct plan, not exposed as tools) ----------
# -----------------------------------------------------------------------------

def _identify_company(partial_name: str) -> str:
    """Return the *exact* canonical company name that contains *partial_name*.

    We purposefully make the search case-insensitive so that the hard-coded
    string below does not need to match the DB entry verbatim.  In a realistic
    agent run this step would correspond to: "List everything you have, scan
    for the company I'm interested in, pick the exact string to use with the
    other tools" – i.e. a multi-hop reasoning path.
    """
    matches = [c for c in list_all_companies() if partial_name.lower() in c.lower()]
    if not matches:
        raise ValueError(f"No company whose name contains '{partial_name}'.")
    if len(matches) > 1:
        raise ValueError(
            f"Ambiguous company identifier '{partial_name}'. Matches: {matches}"
        )
    return matches[0]


# -----------------------------------------------------------------------------
# Main routine – executed by the evaluation harness
# -----------------------------------------------------------------------------

def main() -> str:
    # 1. Discover the canonical name for the target company.
    company_name = _identify_company("delphi automotive plc")

    # 2. Retrieve the *first* and *last* recorded close prices via the official
    #    abstractions (two separate tool calls).
    start_date, start_price = get_first_recorded_close_price(company_name)
    end_date, end_price = get_last_recorded_close_price(company_name)

    # 3. Compute the total percentage return over the whole span.
    total_return_pct = compute_percentage_return(start_price, end_price)

    # 4. Format as required (two decimal places followed by '%').
    return f"{total_return_pct:.2f}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the ground-truth answer using the augmented tool set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer string will be written.",
    )
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
