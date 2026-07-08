import argparse, re, json, math, sys

def extract_percentage(text:str)->float:
    # look for pattern like "19% ( 19 % ) of our fleet operates on natural gas"
    perc_pattern = re.compile(r"(\d+(?:\.\d+)?)\s*%[^\n]*fleet operates on natural gas", re.IGNORECASE)
    m = perc_pattern.search(text)
    if not m:
        raise ValueError("Percentage of fleet converted to CNG not found in scenario text")
    return float(m.group(1))

def extract_total_fleet(table_text:str)->int:
    # Table rows delimited by newlines and bars.
    for line in table_text.splitlines():
        if line.lower().startswith('|total'):
            # example line: |total|15900|7.7|
            parts = [p.strip() for p in line.strip('|').split('|')]
            # parts[1] should be approximate number of vehicles
            return int(parts[1].replace(',',''))
    raise ValueError("Total fleet row not found in table")

def compute_converted_vehicles(percentage:float,total:int)->int:
    # According to description, "approximately 19%" so we round to nearest integer
    return int(round(percentage/100.0*total))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',required=True,help='file to write the answer')
    args = parser.parse_args()

    scenario_text = (
        "acquire operations and facilities from municipalities and other local governments , as they increasingly seek to raise capital and reduce risk .\n"
        "we realize synergies from consolidating businesses into our existing operations , whether through acquisitions or public-private partnerships , which allows us to reduce capital expenditures and expenses associated with truck routing , personnel , fleet maintenance , inventories and back-office administration .\n"
        "operating model the goal of our operating model pillar is to deliver a consistent , high-quality service to all of our customers through the republic way : one way .\n"
        "everywhere .\n"
        "every day .\n"
        "this approach of developing standardized processes with rigorous controls and tracking allows us to leverage our scale and deliver durable operational excellence .\n"
        "the republic way is the key to harnessing the best of what we do as operators and translating that across all facets of our business .\n"
        "a key enabler of the republic way is our organizational structure that fosters a high performance culture by maintaining 360-degree accountability and full profit and loss responsibility with local management , supported by a functional structure to provide subject matter expertise .\n"
        "this structure allows us to take advantage of our scale by coordinating functionally across all of our markets , while empowering local management to respond to unique market dynamics .\n"
        "we have rolled out several productivity and cost control initiatives designed to deliver the best service possible to our customers in the most efficient and environmentally sound way .\n"
        "fleet automation approximately 75% ( 75 % ) of our residential routes have been converted to automated single-driver trucks .\n"
        "by converting our residential routes to automated service , we reduce labor costs , improve driver productivity , decrease emissions and create a safer work environment for our employees .\n"
        "additionally , communities using automated vehicles have higher participation rates in recycling programs , thereby complementing our initiative to expand our recycling capabilities .\n"
        "fleet conversion to compressed natural gas ( cng ) approximately 19% ( 19 % ) of our fleet operates on natural gas .\n"
        "we expect to continue our gradual fleet conversion to cng as part of our ordinary annual fleet replacement process .\n"
        "we believe a gradual fleet conversion is the most prudent approach to realizing the full value of our previous fleet investments .\n"
        "approximately 30% ( 30 % ) of our replacement vehicle purchases during 2017 were cng vehicles .\n"
        "we believe using cng vehicles provides us a competitive advantage in communities with strict clean emission initiatives that focus on protecting the environment .\n"
        "although upfront capital costs are higher , using cng reduces our overall fleet operating costs through lower fuel expenses .\n"
        "as of december 31 , 2017 , we operated 37 cng fueling stations .\n"
        "standardized maintenance based on an industry trade publication , we operate the seventh largest vocational fleet in the united states .\n"
        "as of december 31 , 2017 , our average fleet age in years , by line of business , was as follows : approximate number of vehicles approximate average age ."
    )

    table_text = (
        "||approximate number of vehicles|approximate average age|\n"
        "|-|-|-|\n"
        "|residential|7200|7.5|\n"
        "|small-container|4600|7.1|\n"
        "|large-container|4100|8.8|\n"
        "|total|15900|7.7|"
    )

    percentage = extract_percentage(scenario_text)
    total_fleet = extract_total_fleet(table_text)
    converted = compute_converted_vehicles(percentage,total_fleet)

    with open(args.output,'w') as f:
        f.write(str(converted))

if __name__=='__main__':
    main()