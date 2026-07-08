import argparse
from typing import List, Dict, Optional

from tools_augmented import (
    list_acquisitions,
    get_ownership_details,
    get_cash_consideration,
    list_acquisition_locations,
    compute_implied_total_value,
)

################################################################################
# Helper utilities (kept *local* – NOT exposed as tools)                       #
################################################################################

def _safe_get_ownership(acq_id: int) -> Optional[Dict]:
    """Wrapper around `get_ownership_details` that returns *None* when the
    underlying tool raises *ValueError* (i.e. the row is missing).  This allows
    the reference plan to gracefully skip incomplete noise rows that may exist
    in the augmented database.
    """
    try:
        return get_ownership_details(acq_id)
    except ValueError:
        return None


def _is_prc_location(acq_id: int) -> bool:
    """Return *True* when any recorded location string exhibits PRC-specific
    keywords.  We purposely perform string matching (rather than querying the
    DB directly) so that the reference solution demonstrates a *multi-hop*
    pattern that the agent must replicate via the exposed `list_acquisition_locations`
    tool.
    """
    locs = list_acquisition_locations(acq_id)
    keywords = ("prc", "china", "foshan", "sanshui")
    for loc in locs:
        low = loc.lower()
        if any(kw in low for kw in keywords):
            return True
    return False


def _identify_target_deal(candidates: List[Dict]) -> int:
    """Given a list of acquisitions announced in **June-2010**, pinpoint the
    Sanshui (Foshan) PRC JV transaction.

    Selection hierarchy:
        1. Unique *65-percent* ownership change (preferred and deterministic).
        2. Fallback to the unique candidate whose location matches PRC keywords.
        3. If multiple (or zero) candidates survive, raise an error.
    """
    # ------------------------------------------------------------------
    # Filter out rows lacking an ownership record – they are unusable for
    # the subsequent implied-value computation anyway.
    # ------------------------------------------------------------------
    enriched_rows: List[Dict] = []
    for row in candidates:
        own = _safe_get_ownership(row["id"])
        if own is None:
            continue  # skip incomplete distractor rows
        row_with_own = {**row, **own}
        enriched_rows.append(row_with_own)

    if not enriched_rows:
        raise RuntimeError("No usable acquisition rows with ownership data found for June-2010.")

    # 1️⃣  First pass – look for the unique 65-percent acquisition.
    sixty_five_ids = [r["id"] for r in enriched_rows if abs(r["percent_acquired"] - 65.0) < 1e-6]
    if len(sixty_five_ids) == 1:
        return sixty_five_ids[0]

    # 2️⃣  Second pass – match on PRC-specific location heuristics.
    prc_ids = [r["id"] for r in enriched_rows if _is_prc_location(r["id"])]
    prc_ids = list(set(prc_ids))  # de-dupe for safety
    if len(prc_ids) == 1:
        return prc_ids[0]

    # 3️⃣  Ambiguous – raise so that we notice issues during test runs.
    raise RuntimeError("Unable to uniquely identify the PRC JV deal for June-2010.")


def _format_answer(value: float) -> str:
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


################################################################################
# Main execution entry-point                                                   #
################################################################################

def main():  # noqa: D401
    """Compute the implied enterprise value of the June-2010 PRC JV acquisition."""

    parser = argparse.ArgumentParser(description="Reference solution for the augmented environment.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step-1 ▶ Retrieve all acquisitions announced in June-2010.
    june_2010_acqs = list_acquisitions(month=6, year=2010)

    # Step-2 ▶ Pinpoint the target transaction (multi-hop reasoning).
    target_id = _identify_target_deal(june_2010_acqs)

    # Step-3 ▶ Gather financial inputs from individual tools.
    ownership = get_ownership_details(target_id)
    financials = get_cash_consideration(target_id)  # auto-converts to USD when needed

    implied_value = compute_implied_total_value(
        cash_consideration_musd=financials["amount_millions"],
        percent_acquired=ownership["percent_acquired"],
    )

    answer_str = _format_answer(implied_value)
    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
