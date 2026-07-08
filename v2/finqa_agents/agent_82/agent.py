import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation environment will provide smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – import after smolagents setup is fine
    list_all_metric_codes,
    get_metric_id_by_code,
    get_metric_description,
    fetch_yearly_value,
    fetch_quarterly_value,
    compute_decrease,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – each must have a Google-style docstring so that smolagents
#  can build the correct JSON schema for function calling.
# ---------------------------------------------------------------------------


@tool
def list_all_metric_codes_tool() -> List[str]:
    """Return every metric code stored in the finance database.

    Returns:
        List[str]: All metric-code strings (sorted alphabetically).
    """

    return list_all_metric_codes()


@tool
def get_metric_id_by_code_tool(metric_code: str) -> int:  # noqa: D401
    """Translate a *metric_code* into its internal numeric id.

    Args:
        metric_code (str): The metric code, e.g. ``"pension_expense_including_special_items"``.

    Returns:
        int: The primary-key id corresponding to the supplied code.
    """

    return get_metric_id_by_code(metric_code)


@tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description for a given metric code.

    Args:
        metric_code (str): Metric identifier whose description is requested.

    Returns:
        str: The description text stored in the database.
    """

    return get_metric_description(metric_code)


@tool
def fetch_yearly_value_tool(metric_id: int, year: int) -> float:
    """Retrieve the annual value for *metric_id* in the specified fiscal year.

    Args:
        metric_id (int): Internal numeric id of the metric.
        year (int): Fiscal year of interest (e.g. 2019).

    Returns:
        float: The stored numeric value (currency or percentage).
    """

    return fetch_yearly_value(metric_id, year)


@tool
def fetch_quarterly_value_tool(metric_code: str, year: int, quarter: int) -> float:
    """Retrieve the quarterly figure for a metric.

    Args:
        metric_code (str): Human-readable metric identifier.
        year (int): Fiscal year (e.g. 2019).
        quarter (int): Quarter number (1–4).

    Returns:
        float: The recorded value for that quarter.
    """

    return fetch_quarterly_value(metric_code, year, quarter)


@tool
def compute_decrease_tool(prior_year_amount: float, later_year_amount: float) -> float:
    """Calculate *prior − later* and round to one decimal place.

    Args:
        prior_year_amount (float): Amount for the earlier year (e.g. 2018).
        later_year_amount (float): Amount for the later year (e.g. 2019).

    Returns:
        float: The decrease (positive number if the value fell).
    """

    return compute_decrease(prior_year_amount, later_year_amount)


@tool
def compute_percentage_change_tool(prior_year_amount: float, later_year_amount: float) -> float:
    """Compute the percent change from *prior* to *later* amount.

    Args:
        prior_year_amount (float): Value for the earlier year.
        later_year_amount (float): Value for the later year.

    Returns:
        float: Percentage change (negative implies a decrease).
    """

    return compute_percentage_change(prior_year_amount, later_year_amount)


# ---------------------------------------------------------------------------
#  Build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a configured `ToolCallingAgent` wired to the finance toolset."""

    tool_objs = [
        list_all_metric_codes_tool,
        get_metric_id_by_code_tool,
        get_metric_description_tool,
        fetch_yearly_value_tool,
        fetch_quarterly_value_tool,
        compute_decrease_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=8,  # sufficient for this task
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative style acceptable
    """Run the agent on a user-supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Execute the LLM-powered finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text).")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the full agent reasoning & tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / compatible chat-model id.")
    parser.add_argument("--api_key", default=None, help="Provider API key.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # Persist final answer ---------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip())

    # Persist verbose trace --------------------------------------------------
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
