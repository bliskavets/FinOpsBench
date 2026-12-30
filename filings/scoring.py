"""Filings scoring: numeric match with the tolerance of the reference answer, or yes/no match."""
import re
from typing import Tuple, Union

# Regular expression for finding numbers in text
numbers = re.compile(r'([+-]?([0-9,]*\.\d+|\d[0-9,]*))(\s*%)?')


def extract_number_from_answer(answer: str) -> Tuple[Union[float, str], int]:
    """
    Extract a numeric value from an answer string.

    Args:
        answer: The answer text to extract a number from

    Returns:
        A tuple containing:
        - The extracted number as a float or "no answer" if not found
        - The precision of the number (number of decimal places)
    """
    matches = numbers.findall(answer)
    if len(matches) == 0:
        return "no answer", 0
    found = matches[-1]
    num, _, percent = found
    percent = percent.endswith('%')
    value = float(num.replace(',', ''))
    point = num.find('.')
    precision = 0 if point == -1 else len(num) - point - 1
    if percent:
        value /= 100
        precision += 2
    return value, precision


def compare_numeric_answers(pred: str, answer: str) -> bool:
    """
    Compare a predicted numeric answer with the ground truth answer.

    Args:
        pred: The predicted answer text
        answer: The ground truth answer text

    Returns:
        True if the answers match within the appropriate precision, False otherwise
    """
    pred_value, _ = extract_number_from_answer(pred)
    answer_value, answer_precision = extract_number_from_answer(answer)

    if pred_value == "no answer":
        return False
    if answer_value == "no answer":
        print(f'no GT answer in "{answer}"; pred: "{pred}"')
        return False

    # compare up to answer_precision
    return abs(pred_value - answer_value) <= 10**(-answer_precision)*0.6


def compare_boolean_answers(pred: str, answer: str) -> bool:
    """
    Compare a predicted boolean answer with the ground truth answer.

    Args:
        pred: The predicted answer text
        answer: The ground truth answer text

    Returns:
        True if the answers match, False otherwise
    """
    pred = pred.lower().strip()
    if pred in ['true', 'false']:
        pred = 'yes' if pred == 'true' else 'no'
    answer = answer.lower().strip()
    return pred == answer


def compare_answers(pred: str, answer: str) -> bool:
    """
    Compare a predicted answer with the ground truth answer.
    Automatically determines whether to use boolean or numeric comparison.

    Args:
        pred: The predicted answer text
        answer: The ground truth answer text

    Returns:
        True if the answers match, False otherwise
    """
    if answer.lower().strip() in ['yes', 'no']:
        return compare_boolean_answers(pred, answer)
    else:
        return compare_numeric_answers(pred, answer)
