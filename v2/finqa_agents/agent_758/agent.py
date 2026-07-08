import argparse
import json
from pathlib import Path
from typing import List, Tuple, Union, Optional

# ---------------------------------------------------------------------------
# smolagents imports – we wrap domain-specific functions as callable tools
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent          # type: ignore
    from smolagents.models import OpenAIModel        # type: ignore
except ImportError as exc:  # pragma: no cover – supplied by evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Augmented tool-set (import real Python helpers from our domain module)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_year_descriptor,
    get_commitments_for_year,
    get_all_minimum_commitments,
    sum_amounts,
    calculate_total_minimum_commitments,
    calculate_percentage,
    # ‑- Distractors (still exposed) ‑-
    list_marketing_channels,
    get_marketing_channel_spend,
    list_commitment_types_for_year,
)

###############################################################################
# 1.  Wrap each Python function with the `@tool` decorator so the LLM can call
#     it via the OpenAI tool-calling interface.  **Every docstring MUST provide
#     parameter descriptions** – otherwise smolagents will raise an error.
###############################################################################

@_make_tool
def resolve_year_descriptor_tool(descriptor: str) -> int:
    """Return the internal *year_id* for a textual year descriptor.

    Args:
        descriptor (str): Year descriptor such as "2012" or "2017 and thereafter".

    Returns:
        int: The surrogate primary-key `year_id` representing the descriptor in
        the database.
    """
    return resolve_year_descriptor(descriptor)


@_make_tool
def get_commitments_for_year_tool(year_id: int, commitment_type: Optional[str] = None) -> List[int]:
    """Fetch commitment amounts (thousands USD) for a given year.

    Args:
        year_id (int): Internal surrogate key obtained from
            `resolve_year_descriptor_tool`.
        commitment_type (Optional[str]): If provided, filter by commitment_type
            (e.g., "minimum", "incentive", "product").  If *None*, all
            commitment rows for the year are returned.

    Returns:
        List[int]: A list of monetary amounts (in thousands of USD).
    """
    return get_commitments_for_year(year_id, commitment_type)


@_make_tool
def get_all_minimum_commitments_tool() -> List[int]:
    """Return all *minimum* commitment amounts across every year.

    Returns:
        List[int]: Monetary amounts (thousands USD) classified as "minimum".
    """
    return get_all_minimum_commitments()


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Sum a list of integer amounts.

    Args:
        amounts (List[int]): Monetary amounts expressed in thousands of USD.

    Returns:
        int: The aggregate sum (thousands USD).
    """
    return sum_amounts(amounts)


@_make_tool
def calculate_total_minimum_commitments_tool() -> int:
    """Return the grand-total of *minimum* commitments.

    Returns:
        int: Aggregate of all minimum commitments (thousands USD).
    """
    return calculate_total_minimum_commitments()


@_make_tool
def calculate_percentage_tool(
    numerator: Union[int, float],
    denominator: Union[int, float],
    decimal_places: int = 1,
) -> str:
    """Compute and format a percentage value.

    Args:
        numerator (Union[int, float]): The numerator of the fraction.
        denominator (Union[int, float]): The denominator of the fraction.
        decimal_places (int, optional): Number of decimal places to keep.
            Defaults to **1**.

    Returns:
        str: Percentage formatted as a string (e.g., "31.2%").
    """
    return calculate_percentage(numerator, denominator, decimal_places)

# --------------------------  Distractor tools  ----------------------------- #

@_make_tool
def list_marketing_channels_tool() -> List[Tuple[str, int]]:
    """List marketing channels and their annual spend.

    Returns:
        List[Tuple[str, int]]: Tuples of (channel_name, spend_thousands).
    """
    return list_marketing_channels()


@_make_tool
def get_marketing_channel_spend_tool(channel_name: str) -> int:
    """Return the annual spend for a specific marketing channel.

    Args:
        channel_name (str): Human-readable channel name (e.g., "TV").

    Returns:
        int: Annual spend (thousands USD).
    """
    return get_marketing_channel_spend(channel_name)


@_make_tool
def list_commitment_types_for_year_tool(year_descriptor: str) -> List[str]:
    """List the distinct commitment types recorded for a given year.

    Args:
        year_descriptor (str): Year descriptor such as "2012".

    Returns:
        List[str]: Commitment types present for the specified year.
    """
    return list_commitment_types_for_year(year_descriptor)

###############################################################################
# 2.  Deterministic fallback agent (no LLM) – useful for offline evaluation.
###############################################################################

class _DeterministicAgent:
    """A minimal agent that follows the optimal tool path deterministically."""

    class _Result:
        def __init__(self, output: str):
            self.output = output
            self.messages = [
                "local-rules agent: produced answer deterministically without LLM calls."
            ]

    def run(self, _prompt: str):
        # 1️⃣  Resolve year descriptor → year_id
        yr_id = resolve_year_descriptor("2012")
        # 2️⃣  Get minimum commitments for 2012 and sum them
        amt_2012 = sum_amounts(
            get_commitments_for_year(yr_id, commitment_type="minimum")
        )
        # 3️⃣  Denominator – total of all minimum commitments
        total_min = calculate_total_minimum_commitments()
        # 4️⃣  Compute percentage
        answer = calculate_percentage(amt_2012, total_min, decimal_places=1)
        return self._Result(answer)

###############################################################################
# 3.  Factory that builds either the deterministic stub or a ToolCallingAgent
###############################################################################

def _gather_tools():
    """Return a list of tool objects that the LLM can invoke."""
    return [
        resolve_year_descriptor_tool,
        get_commitments_for_year_tool,
        get_all_minimum_commitments_tool,
        sum_amounts_tool,
        calculate_total_minimum_commitments_tool,
        calculate_percentage_tool,
        # Distractors
        list_marketing_channels_tool,
        get_marketing_channel_spend_tool,
        list_commitment_types_for_year_tool,
    ]


def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create an agent instance based on *model_name*.

    If `model_name == "local-rules"`, a deterministic, non-LLM agent is
    returned.  Otherwise, a real `ToolCallingAgent` backed by the specified LLM
    is created.
    """
    if model_name == "local-rules":
        return _DeterministicAgent()

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_gather_tools(),
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 4.  CLI entry-point                                                        #
###############################################################################


def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the sponsorship QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model ID or 'local-rules'")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if required)")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    answer = str(result.output).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(answer)

    messages_serialisable = [str(m) for m in getattr(result, "messages", [])]
    verbose_payload = {
        "output": answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
