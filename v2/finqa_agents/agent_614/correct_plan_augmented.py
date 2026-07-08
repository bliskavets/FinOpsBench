import argparse

from tools_augmented import (
    resolve_entity,
    list_all_entities,
    get_fiscal_dates_for_range,
    fetch_cumulative_return,
    compute_difference,
)


# -----------------------------------------------------------------------------
#                               HELPER ROUTINES
# -----------------------------------------------------------------------------

def _safe_resolve(name_hint: str) -> int:
    """Return the *entity_id* for the disclosure row that matches *name_hint*.

    The helper first tries the direct `resolve_entity()` lookup.  If that fails
    (because of subtle spacing / punctuation mismatches between the hint and
    the value stored in the DB), we perform a fallback search that scans every
    entity name and picks the first one that **contains** all non-trivial
    tokens from the hint (case-insensitive).  This makes the solution resilient
    against minor data-cleaning quirks that slipped through the earlier steps.
    """
    try:
        return resolve_entity(name_hint)
    except Exception:
        # ------------------------------------------------------------------
        # Tokenise the *hint*:  strip punctuation that could thwart a naive
        # containment test and then split on whitespace.
        # ------------------------------------------------------------------
        import re

        tokens = [t for t in re.sub(r"[&.,]", " ", name_hint.lower()).split() if t]
        if not tokens:
            raise  # re-raise original error – we have nothing to work with

        # Examine every entity name in the database and pick the first that
        # contains **all** tokens.
        for candidate in list_all_entities():
            cand_norm = re.sub(r"[&.,]", " ", candidate.lower())
            if all(tok in cand_norm.split() for tok in tokens):
                return resolve_entity(candidate)  # happy path

        # Still nothing – bubble up the original error.
        raise


# -----------------------------------------------------------------------------
#                               CORE SOLUTION
# -----------------------------------------------------------------------------

def main(output_path: str):
    """Compute the requested difference in cumulative total return and save it."""

    # 1️⃣  Map the disclosure names to internal IDs (robustly).
    netapp_id = _safe_resolve("netapp inc .")
    it_index_id = _safe_resolve("s&p 500 information technology")

    # 2️⃣  Locate the fiscal-date label that corresponds to the *period end*.
    #     We purposefully go through the helper (extra hop, mirrors agent path).
    target_dates = get_fiscal_dates_for_range("4/14", "4/14")  # → ["4/14"]
    if not target_dates:
        raise RuntimeError("Fiscal date '4/14' is missing from the database.")
    target_date = target_dates[0]

    # 3️⃣  Fetch the cumulative-return figures for both entities.
    netapp_val = fetch_cumulative_return(netapp_id, target_date)
    it_index_val = fetch_cumulative_return(it_index_id, target_date)

    # 4️⃣  Compute the delta (NetApp − IT index) and pretty-print.
    diff = compute_difference(netapp_val, it_index_val)
    answer = f"{diff:.2f}%"  # keep sign, two decimals

    # 5️⃣  Persist so that the evaluation harness can verify.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


# -----------------------------------------------------------------------------
#                               CLI ENTRY-POINT
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ground-truth answer.")
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()
    main(args.output)
