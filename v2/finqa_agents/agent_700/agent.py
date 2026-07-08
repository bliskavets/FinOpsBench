import argparse
import json
from pathlib import Path
from typing import List, Tuple, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected in eval container
    raise ImportError(
        "The 'smolagents' package is required for agent.py to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our *augmented* toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_category_code,
    fetch_quarterly_interest_expense,
    sum_amounts_thousand,
    convert_thousand_to_million,
    compute_percent_increase,
    # Distractors
    get_random_operating_expense_sample,
    list_available_categories,
)

################################################################################
# 1️⃣  Wrap helper functions into JSON-schema compliant *tools*
################################################################################


@_tool
def lookup_category_code_tool(description: str) -> str:
    """Map a plain-English expense-category *description* to its internal code.

    Args:
        description: Human readable identifier such as "continuing_operations".

    Returns:
        The compact category code used inside the database (e.g. "CO").
    """
    return lookup_category_code(description)


@_tool
def fetch_quarterly_interest_expense_tool(year: int, category_code: str) -> List[float]:
    """Retrieve the four quarterly interest-expense figures.

    Args:
        year: Fiscal year (e.g. 2012).
        category_code: Compact category identifier obtained from
            `lookup_category_code_tool` (e.g. "CO").

    Returns:
        A list of 4 floats (thousands USD) ordered Q1→Q4.
    """
    return fetch_quarterly_interest_expense(year, category_code)


@_tool
def sum_amounts_thousand_tool(amounts: List[float]) -> float:
    """Sum monetary amounts expressed in thousands of USD.

    Args:
        amounts: List of values (thousands USD).

    Returns:
        The aggregated amount (thousands USD).
    """
    return sum_amounts_thousand(amounts)


@_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert *thousands* USD to *millions* USD.

    Args:
        amount_thousand: Monetary value in thousands of USD.

    Returns:
        Same amount expressed in millions of USD.
    """
    return convert_thousand_to_million(amount_thousand)


@_tool
def compute_percent_increase_tool(old_value: float, new_value: float) -> float:
    """Compute percent increase from *old_value* to *new_value*.

    Args:
        old_value: Base figure.
        new_value: Updated / comparative figure.

    Returns:
        Percentage change computed as `(new-old)/old*100`.
    """
    return compute_percent_increase(old_value, new_value)

# ---------------------------------------------------------------------------
#  Distractor tools – present but not required on the golden path
# ---------------------------------------------------------------------------


@_tool
def get_random_operating_expense_sample_tool(year: int, quarter: int) -> float:
    """Return operating-expense sample (category 'OE') for a given period.

    This is a *distractor* tool and is **not** required for the optimal
    solution path.

    Args:
        year: Fiscal year of interest.
        quarter: Quarter number (1-4).

    Returns:
        Operating expense in thousands of USD for the specified period.
    """
    return get_random_operating_expense_sample(year, quarter)


@_tool
def list_available_categories_tool() -> List[Tuple[str, str]]:
    """List all expense categories present in the database.

    Returns:
        A list of `(category_code, description)` tuples sorted by code.
    """
    return list_available_categories()

################################################################################
# 2️⃣  Helper to build the ToolCallingAgent
################################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_suite = [
        lookup_category_code_tool,
        fetch_quarterly_interest_expense_tool,
        sum_amounts_thousand_tool,
        convert_thousand_to_million_tool,
        compute_percent_increase_tool,
        # distractors
        get_random_operating_expense_sample_tool,
        list_available_categories_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

################################################################################
# 3️⃣  Utilities for serialising smolagents messages so they are JSON friendly
################################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    serialised: List[Any] = []
    for m in msgs:
        if hasattr(m, "to_dict") and callable(getattr(m, "to_dict")):
            serialised.append(m.to_dict())
        else:
            # Fallback: best-effort serialisation via __dict__ or str
            try:
                serialised.append(m.__dict__)
            except AttributeError:
                serialised.append(str(m))
    return serialised

################################################################################
# 4️⃣  CLI entry-point
################################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the LLM agent on the Duke Realty scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file to store reasoning & tool calls history"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist plain answer
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # ------------------------------------------------------------------
    # 4️⃣  Persist verbose trace (messages + tool usage)
    # ------------------------------------------------------------------
    possible_attrs = ["tool_calls", "calls", "tool_invocations"]
    tool_history = None
    for attr in possible_attrs:
        if hasattr(result, attr):
            tool_history = getattr(result, attr)
            break

    trace = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),
        "tool_history": tool_history,
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()