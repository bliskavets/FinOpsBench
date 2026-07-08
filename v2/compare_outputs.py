from typing import Union, Tuple
from pathlib import Path
import re
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings, cli_parse_args=True, cli_enforce_required=True):
    output: str = Field(..., cli_name="output")
    old_output_format: bool = Field(False, cli_name="get data from old output format")

ROOT = Path.cwd()
gt_fname = 'initial_solution.txt'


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


def get_output_file(agent_dir: Path, settings: Settings) -> Path:
    if settings.old_output_format:
        return agent_dir / (settings.output + '.txt')
    else:
        return ROOT / "exp" / settings.output / (agent_dir.name + '.txt')


if __name__ == '__main__':
    count = 0
    good = 0
    absent_gt = 0
    settings = Settings()
    agent_dir = ROOT / "finqa_agents"
    for d in agent_dir.iterdir():
        if not d.is_dir() or not d.name.startswith('agent_'):
            continue
        gt_output_file = d / gt_fname
        if not gt_output_file.exists():
            absent_gt += 1
            continue

        output_file = get_output_file(d, settings)
        if output_file.exists():
            count += 1
            agent_output = output_file.read_text().strip()
            agent_output = agent_output.split('</think>')[-1].strip()
            gt_output = gt_output_file.read_text().strip()
            if compare_answers(agent_output, gt_output):
                good += 1
            else:
                print(f'Agent {d.name} bad: {agent_output} != {gt_output}')

    print(f'Absent GT: {absent_gt}')
    print(f'Total items: {count}')
    print(f'Good results: {good}/{count} ({good/count*100:.2f}%)')
