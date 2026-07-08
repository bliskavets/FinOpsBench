import argparse
from pathlib import Path

from tools_augmented import (
    search_properties,
    get_property_carrying_amount,
    list_aro_components,
    get_aro_component_amount,
    convert_thousand_to_million,
    calculate_percentage,
)


def _find_proved_oil_gas_property_id() -> int:
    """Locate the property_id that corresponds to proved oil & gas properties.

    The augmented DB may hold several records whose description contains the
    words "proved" and "oil & gas".  The function returns the *first* match.
    If no such property exists, it raises an error – this should never happen
    in the well-formed synthetic dataset.
    """
    candidates = search_properties("proved oil & gas")
    if not candidates:
        raise RuntimeError("No proved oil & gas properties found in database")
    # candidates: List[Tuple[int, str]] – we just need the ID of the first one
    return candidates[0][0]


def _fetch_beginning_aro_balance_million(year: int) -> float:
    """Return the *beginning* balance of the Asset Retirement Obligation for
    the requested *year* in million USD.
    """
    # Discover which components are stored for the given year (extra safety)
    components = list_aro_components(year)
    target_component = "carrying_amount_at_beginning"
    if target_component not in components:
        raise RuntimeError(
            f"Component '{target_component}' not found for year {year}. Available: {components}"
        )

    amount_thousand = get_aro_component_amount(year, target_component)
    if amount_thousand is None:
        raise RuntimeError(
            f"Could not retrieve ARO beginning balance for year {year} (component: {target_component})"
        )

    return convert_thousand_to_million(amount_thousand)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be stored")
    args = parser.parse_args()

    # Step 1: identify the relevant proved oil & gas property
    property_id = _find_proved_oil_gas_property_id()

    # Step 2: obtain its carrying amount for 2017 (in million USD)
    proved_carrying_mln = get_property_carrying_amount(property_id, 2017)
    if proved_carrying_mln is None:
        raise RuntimeError("Missing carrying amount for the proved oil & gas property in 2017")

    # Step 3: fetch total carrying amount at the beginning of 2017 (ARO roll-forward)
    total_carrying_mln = _fetch_beginning_aro_balance_million(2017)

    # Step 4: calculate the desired percentage
    answer = calculate_percentage(proved_carrying_mln, total_carrying_mln, precision=2)

    # Step 5: persist the result
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
