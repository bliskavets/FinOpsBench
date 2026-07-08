import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()

    # Values extracted from the disclosure table in the scenario description.
    cash_payment = 84751           # $ 84.751 million expressed in thousands
    contingent_consideration = 29500  # $ 29.5 million expressed in thousands
    total_purchase_price = 114251     # $ 114.251 million expressed in thousands

    # Portion of the purchase price that is contingent consideration (as a percentage).
    portion = (contingent_consideration / total_purchase_price) * 100

    # Round to one decimal place as shown in the correct answer (25.8%).
    answer = f"{portion:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()