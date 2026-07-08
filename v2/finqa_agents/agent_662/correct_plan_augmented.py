import argparse

from tools_augmented import (
    get_category_id_by_name,
    list_category_ids,
    get_category_details,
    get_capital_expenditure,
    calculate_percentage_decrease,
)


def _resolve_capex_gaap_category_id() -> int:
    """Return the *category_id* for GAAP-basis **Capital Expenditures**.

    The function first tries a direct lookup via ``get_category_id_by_name``.
    If that fails (e.g. because of an unexpected whitespace / punctuation
    mismatch in the name stored inside the DB), we fall back to scanning all
    GAAP categories and picking the one whose *name* contains the substring
    "capital expenditures" (case-insensitive).
    """
    try:
        return get_category_id_by_name("Capital Expenditures", "GAAP")
    except Exception:  # pragma: no cover – fallback path
        # ──────────────────────────────────────────────────────────────
        # Fallback: enumerate every GAAP category and heuristically match
        # ──────────────────────────────────────────────────────────────
        gaap_ids = list_category_ids(basis_type="GAAP")
        for cid in gaap_ids:
            details = get_category_details(cid)
            if "capital" in details["name"].lower() and "expenditure" in details[
                "name"
            ].lower():
                return cid
        # If still not found, propagate the original error to signal failure.
        raise ValueError(
            "Could not locate the GAAP category for Capital Expenditures in the DB."
        )


def main():
    """Compute the % decrease in GAAP capital expenditures from 2015 → 2016."""

    # ------------------------------------------------------------------
    # 1️⃣  Identify the relevant category ID (robustly)
    # ------------------------------------------------------------------
    category_id = _resolve_capex_gaap_category_id()

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve expenditure amounts for 2015 and 2016
    # ------------------------------------------------------------------
    amount_2015 = get_capital_expenditure(category_id, 2015)
    amount_2016 = get_capital_expenditure(category_id, 2016)

    # ------------------------------------------------------------------
    # 3️⃣  Calculate the percentage decrease
    # ------------------------------------------------------------------
    pct_decrease = calculate_percentage_decrease(amount_2015, amount_2016)

    # ------------------------------------------------------------------
    # 4️⃣  Format the answer exactly as required
    # ------------------------------------------------------------------
    answer = f"{pct_decrease:.2f}%"

    # ------------------------------------------------------------------
    # 5️⃣  Write answer to the requested output path
    # ------------------------------------------------------------------
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
