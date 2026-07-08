import argparse
from decimal import Decimal, ROUND_HALF_UP

# Import the richer tool-set that sits on top of the *augmented* database.
import tools_augmented as tools


###############################################################################
# Helper – canonical formatting (single decimal place, strip trailing zeros)
###############################################################################

def _format_number(value: float) -> str:
    """Return *value* as a human-readable string with at most one decimal.

    We follow the presentation style used in the original scenario – e.g. the
    correct answer should look like "-31.9" (not "-31.90" or "-31.9000001").
    """
    return (
        Decimal(str(value))
        .quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        .normalize()  # strips superfluous exponent / zeros
        .to_eng_string()
    )


###############################################################################
# Core logic – the *demonstrably multi-hop* reasoning chain
###############################################################################


def compute_net_change_via_components() -> str:
    """Derive the 2008 vs 2007 net-revenue change for Entergy Louisiana.

    High-level plan (requires multiple tool invocations):
    1. Discover the **exact** legal name of the company using a fuzzy search
       (`search_companies`).  Agent only knows a partial name from the task.
    2. Retrieve the granular variance components between 2007 and 2008 via
       `get_revenue_change_components`.
    3. Sum all the signed component amounts.  The total equals the net change
       we are looking for.
    4. Format and return the result.
    """

    # ------------------------------------------------------------------
    # 1) Locate the company.  We expect at least one match that contains
    #    the words "Entergy" and "Louisiana".
    # ------------------------------------------------------------------
    matches = tools.search_companies("Entergy Louisiana")
    if not matches:
        raise RuntimeError("Unable to locate the company in the database.")

    # If multiple matches exist, pick the first one (deterministic ordering in
    # the underlying SQL query).
    company_name = matches[0]

    # ------------------------------------------------------------------
    # 2) Pull the individual variance line-items for 2007 → 2008.
    # ------------------------------------------------------------------
    components = tools.get_revenue_change_components(
        company_name=company_name,
        base_year=2007,
        target_year=2008,
    )

    if not components:
        raise RuntimeError("No variance components found for requested years.")

    # ------------------------------------------------------------------
    # 3) Aggregate the signed values.
    # ------------------------------------------------------------------
    total_change = sum(amount for _desc, amount in components)

    # ------------------------------------------------------------------
    # 4) Human-friendly formatting.
    # ------------------------------------------------------------------
    return _format_number(total_change)


###############################################################################
# CLI entry-point (kept consistent with evaluation harness expectations)
###############################################################################


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2008 net-revenue change for Entergy Louisiana (augmented DB)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written.",
    )
    args = parser.parse_args()

    answer = compute_net_change_via_components()

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
