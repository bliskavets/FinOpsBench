import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our *augmented* toolset       
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligations,
    get_available_period_codes,
    get_obligation_period_amount,
    get_total_amount_for_obligation,
    calculate_percentage,
    find_obligations_by_keyword,
    get_random_distractor_amount,
)

###############################################################################
# ⚙️  Wrap python callables with `@tool` so the LLM can invoke them            
###############################################################################


@_make_tool
def list_all_obligations_tool() -> List[str]:
    """Return every obligation name stored in the contractual-obligations database."""

    return list_all_obligations()


@_make_tool
def get_available_period_codes_tool() -> List[str]:
    """Return the list of disclosure-period codes (e.g., LT1Y, 1_3Y, TOTAL)."""

    return get_available_period_codes()


@_make_tool
def get_obligation_period_amount_tool(obligation_name: str, period_code: str) -> Optional[float]:
    """Return the monetary amount (in millions) for *obligation_name* and *period_code*.

    Args:
        obligation_name (str): Obligation label (case-insensitive).
        period_code (str): Period code such as ``LT1Y`` or ``TOTAL``.

    Returns:
        float | None: The amount in millions, or ``None`` if the cell is blank.
    """

    return get_obligation_period_amount(obligation_name, period_code)


@_make_tool
def get_total_amount_for_obligation_tool(obligation_name: str) -> float:
    """Return the amount recorded for *obligation_name* in the TOTAL period.

    Args:
        obligation_name (str): The exact obligation name whose total amount is requested.

    Returns:
        float: Amount in millions of USD.
    """

    return get_total_amount_for_obligation(obligation_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Compute *part* as a percentage of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.
        decimals (int, optional): Number of decimal places to round to. Defaults to 2.

    Returns:
        float: Percentage rounded to the requested precision.
    """

    return calculate_percentage(part, whole, decimals)


@_make_tool
def find_obligations_by_keyword_tool(keyword: str) -> List[str]:
    """Return obligation names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Substring to search for within obligation names.

    Returns:
        list[str]: Matching obligation names.
    """

    return find_obligations_by_keyword(keyword)


@_make_tool
def get_random_distractor_amount_tool() -> float:
    """Return a random amount from an irrelevant distractor obligation.

    This tool is not helpful for solving the task – it merely increases the
    search space for exploratory agents.

    Returns:
        float: A random distractor amount (in millions).
    """

    return get_random_distractor_amount()


###############################################################################
# 🛠  Agent factory                                                             
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a `ToolCallingAgent` wired to our tools."""

    tools = [
        list_all_obligations_tool,
        get_available_period_codes_tool,
        get_obligation_period_amount_tool,
        get_total_amount_for_obligation_tool,
        calculate_percentage_tool,
        find_obligations_by_keyword_tool,
        get_random_distractor_amount_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,          # generous cap for this task
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


###############################################################################
# 🚀  CLI entry-point                                                          
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the contractual-obligations reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt content
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The RunResult object exposes `.output`; fall back to str(result) if missing
    final_answer = getattr(result, "output", str(result)).strip()

    # ------------------------------------------------------------------
    # Build a serialisable verbose payload
    # ------------------------------------------------------------------
    verbose_payload = {
        "output": getattr(result, "output", None),
        "messages": getattr(result, "messages", None),
        "steps": getattr(result, "steps", None),
    }

    # Ensure JSON serialisability
    for k, v in verbose_payload.items():
        try:
            json.dumps(v)
        except TypeError:
            verbose_payload[k] = str(v)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()