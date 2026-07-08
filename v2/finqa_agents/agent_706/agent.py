import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by evaluation infra
    raise ImportError(
        "This script requires the `smolagents` package. Install it with\n"
        "    pip install smolagents\n" "before running."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligation_names,
    find_obligation_id_by_name,
    find_timeframe_id_by_label,
    list_supported_currency_codes,
    get_amount_mn_for_obligation_timeframe,
    convert_to_usd,
)

###############################################################################
# 1.  Wrap the low-level Python helpers into SmolAgents *tools*               #
###############################################################################


@_make_tool
def list_all_obligation_names_tool() -> List[str]:
    """Return every obligation name available in the synthetic database.

    Returns:
        A list with the exact obligation names (e.g. ["long-term debt", ...]).
    """

    return list_all_obligation_names()


@_make_tool
def find_obligation_id_by_name_tool(name: str) -> int:
    """Resolve an obligation name to its internal numeric identifier.

    Args:
        name: The obligation *name* exactly as stored in the database.

    Returns:
        The primary-key `id` that uniquely identifies the obligation.
    """

    return find_obligation_id_by_name(name)


@_make_tool
def find_timeframe_id_by_label_tool(label: str) -> int:
    """Resolve a timeframe label such as "2013-2014" or "total" to its id.

    Args:
        label: The textual label of the timeframe bucket.

    Returns:
        The numeric identifier corresponding to the timeframe.
    """

    return find_timeframe_id_by_label(label)


@_make_tool
def list_supported_currency_codes_tool() -> List[str]:
    """List the ISO currency codes present in the synthetic database.

    Returns:
        A list such as ["USD", "EUR"].
    """

    return list_supported_currency_codes()


@_make_tool
def get_amount_mn_for_obligation_timeframe_tool(
    obligation_id: int,
    timeframe_id: int,
    currency_code: str = "USD",
) -> float:
    """Fetch the monetary amount (in millions) for a given triple.

    Args:
        obligation_id: Numeric id of the obligation (see find_obligation_id_by_name).
        timeframe_id:  Numeric id of the timeframe (see find_timeframe_id_by_label).
        currency_code: ISO currency code for the desired units (default "USD").

    Returns:
        The amount expressed in millions of the specified currency.
    """

    return get_amount_mn_for_obligation_timeframe(obligation_id, timeframe_id, currency_code)


@_make_tool
def convert_to_usd_tool(amount: float, currency_code: str) -> float:
    """Convert a monetary amount from the given currency into USD.

    Args:
        amount: The monetary amount to convert.
        currency_code: The ISO currency code in which *amount* is denominated.

    Returns:
        The equivalent amount expressed in USD (rounded to 6 decimals).
    """

    return convert_to_usd(amount, currency_code)


###############################################################################
# 2.  Helper that instantiates the ToolCallingAgent                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Factory: wire all tools into a `ToolCallingAgent` instance."""

    tools = [
        list_all_obligation_names_tool,
        find_obligation_id_by_name_tool,
        find_timeframe_id_by_label_tool,
        list_supported_currency_codes_tool,
        get_amount_mn_for_obligation_timeframe_tool,
        convert_to_usd_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # retain interaction details for debugging
        return_full_result=True,
    )


###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry point
    """Run the LLM agent on the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning + tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional, for Azure etc.)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()