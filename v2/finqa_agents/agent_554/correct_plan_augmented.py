import argparse
from typing import Optional

from tools_augmented import (
    get_company_id,
    get_event_id_by_date,
    get_dividend_component,
    convert_amount,
    compute_share_count_millions,
)

def safe_get_usd_amount(event_id: int, component_type: str) -> float:
    """Fetch a dividend component, convert it to plain USD, and return it."""
    data: Optional[tuple] = get_dividend_component(event_id, component_type)
    if data is None:
        raise ValueError(f"{component_type} component missing for event {event_id}")
    amount, unit = data
    # Normalise to raw U.S. dollars irrespective of original scale (USD, USD_MILLIONS, …)
    return convert_amount(amount, unit, target_unit="USD")


def outstanding_shares_millions(company_name: str, declaration_date: str) -> int:
    """Main 5-hop logic chain yielding the number of shares (in millions)."""
    # 1️⃣ company name → company_id
    company_id = get_company_id(company_name)
    if company_id is None:
        raise ValueError("Unknown company")

    # 2️⃣ (company_id, date) → event_id for the dividend declaration
    event_id = get_event_id_by_date(company_id, declaration_date)
    if event_id is None:
        raise ValueError("Dividend event not found for supplied date")

    # 3️⃣ Pull monetary components and normalise to USD
    per_share_usd = safe_get_usd_amount(event_id, "PER_SHARE")
    total_usd = safe_get_usd_amount(event_id, "TOTAL")

    # 4️⃣ Compute implied share count (millions)
    shares_millions = compute_share_count_millions(total_usd, per_share_usd)

    # 5️⃣ For this data set it should be an integer (e.g., 136.0) – round safely
    return int(round(shares_millions))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = outstanding_shares_millions("Humana", "2018-11-02")

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()