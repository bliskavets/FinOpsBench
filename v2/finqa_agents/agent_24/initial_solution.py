import argparse
import re

def extract_percentage(scenario_text: str) -> str:
    lines = scenario_text.split('\n')
    in_table = False
    consolidated_communities = None
    total_communities = None

    for line in lines:
        # Detect start of the table
        if line.strip().startswith('|multifamily|'):
            in_table = True
            continue
        # End of the table is denoted by a line that starts with '----' or when commercial section begins
        if in_table and (line.strip().startswith('----') or line.strip().startswith('|commercial|')):
            break
        if in_table and line.strip().startswith('|'):
            # Remove leading and trailing '|' then split
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) < 3:
                continue
            label = parts[0].lower()
            # communities number is in the second column in this fragment of the table
            if label == 'consolidated' and consolidated_communities is None:
                try:
                    consolidated_communities = int(parts[1].replace(',', ''))
                except ValueError:
                    pass
            elif label == 'total' and total_communities is None:
                try:
                    total_communities = int(parts[1].replace(',', ''))
                except ValueError:
                    pass
            # Once both are found we can break early
            if consolidated_communities is not None and total_communities is not None:
                break
    if consolidated_communities is None or total_communities is None or total_communities == 0:
        raise ValueError("Unable to parse necessary data from the scenario text.")

    percentage = round(consolidated_communities / total_communities * 100, 2)
    # Ensure two decimal places formatting
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing the percentage of consolidated communities among total communities.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()

    # Scenario description with embedded table (normally this would be read from a file or passed in)
    scenario_text = """
2022 level and volatility of interest or capitalization rates or capital market conditions ; 2022 loss of hedge accounting treatment for interest rate swaps ; 2022 the continuation of the good credit of our interest rate swap providers ; 2022 price volatility , dislocations and liquidity disruptions in the financial markets and the resulting impact on financing ; 2022 the effect of any rating agency actions on the cost and availability of new debt financing ; 2022 significant decline in market value of real estate serving as collateral for mortgage obligations ; 2022 significant change in the mortgage financing market that would cause single-family housing , either as an owned or rental product , to become a more significant competitive product ; 2022 our ability to continue to satisfy complex rules in order to maintain our status as a reit for federal income tax purposes , the ability of the operating partnership to satisfy the rules to maintain its status as a partnership for federal income tax purposes , the ability of our taxable reit subsidiaries to maintain their status as such for federal income tax purposes , and our ability and the ability of our subsidiaries to operate effectively within the limitations imposed by these rules ; 2022 inability to attract and retain qualified personnel ; 2022 cyber liability or potential liability for breaches of our privacy or information security systems ; 2022 potential liability for environmental contamination ; 2022 adverse legislative or regulatory tax changes ; 2022 legal proceedings relating to various issues , which , among other things , could result in a class action lawsuit ; 2022 compliance costs associated with laws requiring access for disabled persons ; and 2022 other risks identified in this annual report on form 10-k including under the caption \"item 1a .\nrisk factors\" and , from time to time , in other reports we file with the securities and exchange commission , or the sec , or in other documents that we publicly disseminate .\nnew factors may also emerge from time to time that could have a material adverse effect on our business .\nexcept as required by law , we undertake no obligation to publicly update or revise forward-looking statements contained in this annual report on form 10-k to reflect events , circumstances or changes in expectations after the date on which this annual report on form 10-k is filed .\nitem 1 .\nbusiness .\noverview maa is a multifamily focused , self-administered and self-managed real estate investment trust , or reit .\nwe own , operate , acquire and selectively develop apartment communities located in the southeast , southwest and mid-atlantic regions of the united states .\nas of december 31 , 2018 , we maintained full or partial ownership of apartment communities and commercial properties across 17 states and the district of columbia , summarized as follows: .\n\n----\nTable:\n\n|multifamily|communities|units|\n|-|-|-|\n|consolidated|303|100595|\n|unconsolidated|1|269|\n|total|304|100864|\n|commercial|properties|sq . ft. ( 1 )|\n|consolidated|4|260000|\n----\n\n( 1 ) excludes commercial space located at our multifamily apartment communities , which totals approximately 615000 square feet of gross leasable space .\nour business is conducted principally through the operating partnership .\nmaa is the sole general partner of the operating partnership , holding 113844267 op units , comprising a 96.5% ( 96.5 % ) partnership interest in the operating partnership as of december 31 , 2018 .\nmaa and maalp were formed in tennessee in 1993 .\nas of december 31 , 2018 , we had 2508 full- time employees and 44 part-time employees. .\n"""

    answer = extract_percentage(scenario_text)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()