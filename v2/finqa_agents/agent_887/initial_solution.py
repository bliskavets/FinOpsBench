import argparse, re, sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description (the agent will later receive it via the system prompt)
    scenario_text = (
        "properties flight equipment and fleet renewal as of december 31 , 2016 , american operated a mainline fleet of 930 aircraft . "
        "in 2016 , we continued our extensive fleet renewal program , which has provided us with the youngest fleet of the major u.s . "
        "network carriers . "
        "during 2016 , american took delivery of 55 new mainline aircraft and retired 71 aircraft . "
        "we are supported by our wholly-owned and third-party regional carriers that fly under capacity purchase agreements operating as american eagle . "
        "as of december 31 , 2016 , american eagle operated 606 regional aircraft . "
        "during 2016 , we increased our regional fleet by 61 regional aircraft , we removed and placed in temporary storage one embraer erj 140 aircraft and retired 41 other regional aircraft . "
        "mainline as of december 31 , 2016 , american 2019s mainline fleet consisted of the following aircraft : average seating capacity average ( years ) owned leased total ."
    )

    # 1) Extract the number of deliveries for the mainline fleet in 2016
    delivery_match = re.search(r"took delivery of (\d+) new mainline", scenario_text)
    if not delivery_match:
        sys.stderr.write("Could not find delivery information in scenario text\n")
        sys.exit(1)
    deliveries = int(delivery_match.group(1))

    # 2) Extract the number of retirements for the mainline fleet in 2016
    #    We look in the *same* sentence where deliveries were found to ensure we pick the mainline value (71)
    sentence_with_delivery = re.search(r"(during 2016[^.]*\.)", scenario_text).group(1)
    retirement_match = re.search(r"retired (\d+) aircraft", sentence_with_delivery)
    if not retirement_match:
        sys.stderr.write("Could not find retirement information in scenario text\n")
        sys.exit(1)
    retirements = int(retirement_match.group(1))

    # 3) Compute the net change for 2016 for the mainline fleet
    net_change = deliveries - retirements

    # 4) Write the result
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(net_change))

if __name__ == "__main__":
    main()