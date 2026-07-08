import argparse

from tools_augmented import (
    get_assets_by_category,
    get_total_amount,
    get_total_assets_value,
    get_asset_breakdown,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ACQUISITION_NAME = "GPAP Philippines"

# ---------------------------------------------------------------------------
# Helper utilities (local to this file – *not* exposed as tools)
# ---------------------------------------------------------------------------

def _fallback_total_assets(acq_name: str) -> float:
    """Compute the total-assets figure from the detailed breakdown.

    This routine is only invoked if tools_augmented.get_total_assets_value()
    cannot locate the explicit line item "total assets acquired".  In that
    case we reproduce the amount by *adding up* all primary asset classes and
    *excluding* roll-up / derived lines that would otherwise double-count
    amounts (e.g., "net assets acquired", minority-interest adjustments, …).
    """
    breakdown = get_asset_breakdown(acq_name)

    EXCLUDE_TOKENS = {
        "net assets",          # derived subtotal (total – adjustments)
        "minority interest",   # outside-ownership adjustment (can be neg)
    }

    def _include(key: str) -> bool:
        key_lc = key.lower()
        return all(token not in key_lc for token in EXCLUDE_TOKENS)

    filtered_amounts = [amt for name, amt in breakdown.items() if _include(name)]
    if not filtered_amounts:
        raise ValueError("Could not reconstruct total assets from breakdown.")

    return float(sum(filtered_amounts))


def safe_get_total_assets_value(acq_name: str) -> float:
    """Wrapper that first attempts the dedicated tool, then falls back."""
    try:
        return get_total_assets_value(acq_name)
    except ValueError:
        # Expected path when the explicit line is missing – fall back.
        return _fallback_total_assets(acq_name)


# ---------------------------------------------------------------------------
# Core computation – multi-hop, resilient to missing explicit total
# ---------------------------------------------------------------------------

def compute_tangible_percentage(acq_name: str) -> str:
    """Return the tangible-asset percentage as a string with trailing % sign."""

    # Hop 1 – start with the granular tangible line items
    tangible_line_items = get_assets_by_category(acq_name, category_name="Tangible")

    # Hop 2 – aggregate tangible amount
    tangible_value = get_total_amount(tangible_line_items)

    # Hop 3 – obtain (or reconstruct) the overall total assets figure
    total_assets_value = safe_get_total_assets_value(acq_name)

    if total_assets_value == 0:
        raise ZeroDivisionError("Total assets value is zero – cannot compute percentage.")

    percent = round((tangible_value / total_assets_value) * 100, 1)
    return f"{percent}%"


# ---------------------------------------------------------------------------
# CLI entry-point (used by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute tangible-asset % (augmented version, resilient).")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_tangible_percentage(ACQUISITION_NAME)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
