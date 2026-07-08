import argparse

from tools import list_all_companies, get_stock_price

# -----------------------------------------------------------------------------
# Helper functions (domain logic, *not* tools – they run inside the correct plan
# -----------------------------------------------------------------------------

def compute_total_return_pct(initial: float, final: float) -> float:
    """Return percentage gain/loss between two index values."""
    return (final - initial) / initial * 100.0


def find_exact_company(target_substring: str) -> str:
    """Locate the canonical company name that contains *target_substring*.

    We let the human-readable plan be robust to slight wording differences by
    performing a case-insensitive containment search among all companies in the
    DB.  This shields the downstream logic from typos in the hard-coded string
    and demonstrates a realistic multi-step reasoning pattern (discover list →
    pick item → query facts).
    """
    candidates = [c for c in list_all_companies() if target_substring.lower() in c.lower()]
    if not candidates:
        raise ValueError(f"No company name containing '{target_substring}' found in DB.")
    if len(candidates) > 1:
        # In this small DB we expect uniqueness, but keep a guard just in case.
        raise ValueError(
            f"Ambiguous company substring '{target_substring}'. Matches: {candidates}"
        )
    return candidates[0]


# -----------------------------------------------------------------------------
# Main routine used by the evaluation harness
# -----------------------------------------------------------------------------

def main() -> str:
    # 1. Discover the canonical name for the target firm.
    company_name = find_exact_company("delphi automotive plc")

    # 2. Fetch the relevant index values via the *only* exposed interface.
    initial_price = get_stock_price(company_name, "2011-11-17")
    final_price = get_stock_price(company_name, "2015-12-31")

    # 3. Compute total return over the period.
    total_return = compute_total_return_pct(initial_price, final_price)

    # 4. Format exactly as required (two decimals followed by percent sign).
    return f"{total_return:.2f}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute correct answer for the synthetic finance task.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
