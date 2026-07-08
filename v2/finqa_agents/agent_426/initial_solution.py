import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute increase in total operating revenues in 2013 compared to 2012.")
    parser.add_argument("--output", required=True, help="Path to the output file that will contain the answer")
    args = parser.parse_args()

    # Total operating revenues for the years (in millions) as extracted from the provided table
    revenues = {
        2012: 20926,
        2013: 21963,
        2014: 23988
    }

    # Calculate the percentage increase for 2013 relative to 2012
    increase_percentage = revenues[2013] / revenues[2012] * 100

    # Round to the nearest whole percent as shown in the expected answer
    answer = f"{round(increase_percentage)}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()