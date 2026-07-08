import argparse, re, json, sys, os

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    # Scenario description (provided text)
    scenario_text = (
        "december 2016 acquisition of camber and higher volumes in fleet support and oil and gas services , partially offset by lower nuclear and environmental volumes due to the resolution in 2016 of outstanding contract changes on a nuclear and environmental commercial contract .\n"
        "segment operating income 2018 - operating income in the technical solutions segment for the year ended december 31 , 2018 , was $ 32 million , compared to operating income of $ 21 million in 2017 .\n"
        "the increase was primarily due to an allowance for accounts receivable in 2017 on a nuclear and environmental commercial contract and higher income from operating investments at our nuclear and environmental joint ventures , partially offset by one time employee bonus payments in 2018 related to the tax act and lower performance in fleet support services .\n"
        "2017 - operating income in the technical solutions segment for the year ended december 31 , 2017 , was $ 21 million , compared to operating income of $ 8 million in 2016 .\n"
        "the increase was primarily due to improved performance in oil and gas services and higher volume in mdis services following the december 2016 acquisition of camber , partially offset by the establishment of an allowance for accounts receivable on a nuclear and environmental commercial contract in 2017 and the resolution in 2016 of outstanding contract changes on a nuclear and environmental commercial contract .\n"
        "backlog total backlog as of december 31 , 2018 , was approximately $ 23 billion .\n"
    )

    # Extract 2018 and 2017 operating income values using regex
    pattern = re.compile(
        r"operating income in the technical solutions segment.*?2018 , was \$ ?([0-9]+) million .*?operating income of \$ ?([0-9]+) million in 2017",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.search(scenario_text)
    if not match:
        raise ValueError("Could not find operating income numbers in the scenario text")

    income_2018 = int(match.group(1))
    income_2017 = int(match.group(2))

    growth_rate = (income_2018 - income_2017) / income_2017 * 100.0

    answer = f"{round(growth_rate, 1)}%"  # one decimal place as in the expected answer

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()