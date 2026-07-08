import argparse

def compute_percent_change(old, new):
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values extracted from the table in the scenario description
    # "total long-term debt net of unamortized discounts" for 2012 and 2013
    debt_net_unamortized = {
        2012: 6308,  # in millions
        2013: 6152   # in millions
    }

    percent_change = compute_percent_change(debt_net_unamortized[2012], debt_net_unamortized[2013])

    # Round to one decimal place and append a percent sign as shown in the expected answer
    answer = f"{round(percent_change, 1)}%"

    with open(args.output, "w") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()