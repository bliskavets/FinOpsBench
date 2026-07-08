import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – supplied in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    fetch_category_id_by_code,
    fetch_yearly_amount,
    get_unit_multiplier,
    convert_to_millions,
    is_first_number_greater,
    list_years_for_category,
)

###############################################################################
#                           ↘  TOOL WRAPPERS  ↙                              #
# Every function below is decorated with @tool so that *smolagents* can       #
# expose it to the LLM.  Each docstring must fully describe *all* parameters  #
# (smolagents parses them to auto-generate JSON-schemas).                     #
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every security-category code present in the synthetic database.

    Returns:
        A list with category codes such as ["AFS", "HTM", "TRD", ...].
    """
    return list_all_categories()


@_make_tool
def fetch_category_id_by_code_tool(code: str) -> Optional[int]:
    """Resolve a human-readable security code into its internal identifier.

    Args:
        code: Security category code (e.g., "AFS" or "HTM").

    Returns:
        The integer *category_id* if the code exists, otherwise ``None``.
    """
    return fetch_category_id_by_code(code)


@_make_tool
def fetch_yearly_amount_tool(year: int, category_id: int) -> Optional[Tuple[int, str]]:
    """Retrieve the raw stored amount for a given year & category.

    Args:
        year: Fiscal year of interest (e.g., 2017).
        category_id: Internal identifier obtained via
            ``fetch_category_id_by_code_tool``.

    Returns:
        A tuple ``(amount, unit)`` where *amount* is an integer and *unit* is
        a string such as "USD_thousands".  If no record exists, returns
        ``None``.
    """
    return fetch_yearly_amount(year, category_id)


@_make_tool
def get_unit_multiplier_tool(unit: str) -> Optional[int]:
    """Return the multiplier needed to convert a *unit* tag to plain USD.

    Args:
        unit: Unit label stored in the DB (e.g., "USD_thousands").

    Returns:
        An integer multiplier (e.g., 1000) or ``None`` if the unit is unknown.
    """
    return get_unit_multiplier(unit)


@_make_tool
def convert_to_millions_tool(amount: int, unit: str) -> float:
    """Convert a raw amount tagged with *unit* into **millions of USD**.

    Args:
        amount: Numeric value as stored in the DB.
        unit: Unit label associated with *amount* (e.g., "USD_thousands").

    Returns:
        The amount expressed in millions of USD as a float.
    """
    return convert_to_millions(amount, unit)


@_make_tool
def is_first_number_greater_tool(value1: float, value2: float) -> bool:
    """Generic comparison helper.

    Args:
        value1: First numeric value.
        value2: Second numeric value.

    Returns:
        ``True`` if *value1* is strictly greater than *value2*; otherwise
        ``False``.
    """
    return is_first_number_greater(value1, value2)


@_make_tool
def list_years_for_category_tool(code: str) -> List[int]:
    """List every fiscal year available for a given security category.

    This tool is *not essential* for solving the target question – it merely
    adds breadth to the environment.

    Args:
        code: Security category code (e.g., "AFS").

    Returns:
        A list of years (integers) for which data exists.
    """
    return list_years_for_category(code)


# ---------------------------------------------------------------------------
#              ↘  AGENT CONSTRUCTION (helper factory) ↙                      #
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired with the domain-specific tools.

    Args:
        model_name: Model identifier understood by *smolagents* (e.g.,
            "gpt-3.5-turbo-0613").
        api_key: API key for the chosen model provider.  Can be ``None`` if
            the environment provides it implicitly.
        api_base: Optional custom base URL for the model endpoint.

    Returns:
        A fully-initialised ``ToolCallingAgent`` ready for execution.
    """
    tool_objs = [
        list_all_categories_tool,
        fetch_category_id_by_code_tool,
        fetch_yearly_amount_tool,
        get_unit_multiplier_tool,
        convert_to_millions_tool,
        is_first_number_greater_tool,
        list_years_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#                           ↘  CLI ENTRY-POINT ↙                             #
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine for CLI runners
    """Run the LLM agent on the given system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system-prompt text file",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model name understood by smolagents",
    )
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="Where to store the agent's final answer (yes/no)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to a JSON file with the agent's reasoning & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
