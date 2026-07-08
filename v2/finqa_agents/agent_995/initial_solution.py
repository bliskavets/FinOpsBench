import re
import argparse
from pathlib import Path

table = """
|name and location|number of rooms|owned leased or managed|
|-|-|-|
|loews annapolis hotel annapolis maryland|220|owned|
|loews coronado bay san diego california|440|land lease expiring 2034|
|loews denver hotel denver colorado|185|owned|
|the don cesar a loews hotel st . pete beach florida|347|management contract ( a ) ( b )|
|hard rock hotel at universal orlando orlando florida|650|management contract ( c )|
|loews lake las vegas henderson nevada|493|management contract ( a )|
|loews le concorde hotel quebec city canada|405|land lease expiring 2069|
|the madison a loews hotel washington d.c .|353|management contract expiring 2021 ( a )|
|loews miami beach hotel miami beach florida|790|owned|
|loews new orleans hotel new orleans louisiana|285|management contract expiring 2018 ( a )|
|loews philadelphia hotel philadelphia pennsylvania|585|owned|
|loews portofino bay hotel at universal orlando orlando florida|750|management contract ( c )|
|loews regency hotel new york new york|350|land lease expiring 2013 with renewal option for 47 years|
|loews royal pacific resort at universal orlando orlando florida|1000|management contract ( c )|
|loews santa monica beach hotel santa monica california|340|management contract expiring 2018 with renewal option for5 years ( a )|
|loews vanderbilt hotel nashville tennessee|340|owned|
|loews ventana canyon tucson arizona|400|management contract expiring 2019 ( a )|
|loews hotel vogue montreal canada|140|owned|
"""

def extract_final_year(hotel_name: str) -> int:
    """Extracts the contract final year (including renewals) for the given hotel."""
    # Locate the row for the requested hotel (case-insensitive match)
    row = None
    for line in table.splitlines():
        if hotel_name.lower() in line.lower() and line.strip().startswith('|'):
            row = line
            break
    if row is None:
        raise ValueError(f"Hotel '{hotel_name}' not found in the table.")

    # The management/lease information is in the 3rd column
    parts = row.strip().split('|')
    if len(parts) < 4:
        raise ValueError("Unexpected table format while parsing the row: " + row)
    contract_info = parts[3].strip()

    # Find the base expiry year
    expiry_match = re.search(r'expiring\s+(\d{4})', contract_info)
    if not expiry_match:
        raise ValueError("Could not find expiry year in contract info: " + contract_info)
    expiry_year = int(expiry_match.group(1))

    # Find renewal term (optional)
    renewal_match = re.search(r'option\s+for\s*([0-9]+)\s*years', contract_info)
    if not renewal_match:
        # Sometimes there might be a missing space like 'for5 years'
        renewal_match = re.search(r'option\s+for([0-9]+)\s*years', contract_info)

    if renewal_match:
        renewal_years = int(renewal_match.group(1))
    else:
        renewal_years = 0  # No renewal option found

    final_year = expiry_year + renewal_years
    return final_year

def main():
    parser = argparse.ArgumentParser(description="Compute the final contract year for Loews Santa Monica Beach Hotel.")
    parser.add_argument('--output', required=True, help='Path to write the answer string to.')
    args = parser.parse_args()

    hotel_name = "loews santa monica beach hotel"
    final_year = extract_final_year(hotel_name)

    answer = str(final_year)
    Path(args.output).write_text(answer)

if __name__ == '__main__':
    main()
