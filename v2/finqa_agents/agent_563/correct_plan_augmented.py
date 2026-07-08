import argparse

# Import ONLY the public tools that an agent would also see
from tools_augmented import (
    list_tax_balance_snapshots,
    get_snapshot_amount_thousands,
)

# ---------------------------------------------------------------------------
# Helper utilities (internal, *not* part of the public toolset)
# ---------------------------------------------------------------------------

def _find_snapshot_id(snapshots, fiscal_year, keyword):
    """Return the snapshot_id whose metadata matches both *fiscal_year* and
    contains *keyword* (case-insensitive) inside the balance_date string.

    This helper abstracts away the tiny bit of reasoning an LLM agent would
    need to do when it parses the list returned by `list_tax_balance_snapshots`.
    """
    keyword_lower = keyword.lower()
    for entry in snapshots:
        if entry["fiscal_year"] == fiscal_year and keyword_lower in entry["balance_date"].lower():
            return entry["snapshot_id"]
    raise ValueError(
        f"No snapshot found for fiscal_year={fiscal_year} containing '{keyword}'."
    )


# ---------------------------------------------------------------------------
# Main deterministic solution – mirrors the reasoning path an agent should take
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute net change in unrecognized tax benefits balance from 2007 to 2008 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # 1. Discover ALL snapshots available (first hop)
    snapshots_meta = list_tax_balance_snapshots()

    # 2. Select the *opening* balance (June 1 2007) and the *closing* balance (May 31 2008)
    open_id = _find_snapshot_id(snapshots_meta, 2007, "june 1 2007")
    close_id = _find_snapshot_id(snapshots_meta, 2008, "may 31 2008")

    # 3. Retrieve the monetary amounts for both snapshots (second hop)
    balance_open_thousands = get_snapshot_amount_thousands(open_id)
    balance_close_thousands = get_snapshot_amount_thousands(close_id)

    # 4. Compute net change (closing minus opening)
    net_change_thousands = balance_close_thousands - balance_open_thousands

    # 5. Persist the answer exactly as a plain string (no formatting)
    with open(args.output, "w") as fh:
        fh.write(str(net_change_thousands))


if __name__ == "__main__":
    main()