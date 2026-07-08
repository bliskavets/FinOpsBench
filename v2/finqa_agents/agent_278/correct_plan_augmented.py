import argparse

from tools_augmented import (
    get_countries_with_data_for_year,
    get_cross_border_amount,
    get_kpi_value,
    compute_total_consolidated_assets,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # Step-1  : discover all countries that have 2006 cross-border data
    # ---------------------------------------------------------------
    countries_2006 = get_countries_with_data_for_year(2006)

    # ---------------------------------------------------------------
    # Step-2  : aggregate the per-country amounts to obtain the 2006
    #           total cross-border outstandings (in millions)
    # ---------------------------------------------------------------
    total_cross_border_2006 = 0.0
    for country in countries_2006:
        amount = get_cross_border_amount(country, 2006)
        total_cross_border_2006 += amount

    # ---------------------------------------------------------------
    # Step-3  : fetch the percentage share that those outstandings
    #           represent of consolidated total assets for 2006
    # ---------------------------------------------------------------
    pct_of_assets_2006 = get_kpi_value(2006, "cross_border", "pct_of_total_assets")

    # ---------------------------------------------------------------
    # Step-4  : compute the actual consolidated total assets figure
    # ---------------------------------------------------------------
    total_assets_2006 = compute_total_consolidated_assets(total_cross_border_2006, pct_of_assets_2006)

    answer = f"{total_assets_2006:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()