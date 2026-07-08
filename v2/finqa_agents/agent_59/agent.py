import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as smol_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# domain-specific helper functions (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_minimum_commitment_amount_for_year,
    get_total_minimum_sponsorship_commitments,
    calculate_percentage_whole,
    list_year_labels,
    get_commitment_types,
    get_commitment_amount_by_type,
    get_marketing_categories,
    get_bonus_commitment_amount_for_year,
)

###############################################################################
# smolagents tool wrappers – each with a fully-specified Google-style docstring
###############################################################################


@smol_tool
def get_minimum_commitment_amount_for_year_tool(year_label: str) -> int:
    """Return the *minimum* sponsorship / marketing commitment for ``year_label``.

    Args:
        year_label: The row label identifying the year in question (e.g. "2018" or
            "2022 and thereafter").

    Returns:
        The contractually guaranteed *minimum* payment amount expressed in whole
        U.S. dollars.
    """
    return get_minimum_commitment_amount_for_year(year_label)


@smol_tool
def get_total_minimum_sponsorship_commitments_tool() -> int:
    """Return the aggregate of all minimum sponsorship / marketing commitments.

    Returns:
        The total of all rows labelled as *minimum* commitments, in whole
        U.S. dollars.
    """
    return get_total_minimum_sponsorship_commitments()


@smol_tool
def calculate_percentage_whole_tool(numerator: int, denominator: int) -> str:
    """Convert a ratio to a whole-number percentage string.

    Args:
        numerator: The number that represents the part of the whole (e.g. the
            2018 minimum commitment amount).
        denominator: The number that represents the whole (e.g. the total of
            all minimum commitments).

    Returns:
        A string such as "12%" representing the rounded whole-number percentage
        ``numerator / denominator``.
    """
    return calculate_percentage_whole(numerator, denominator)


# ---------------------------------------------------------------------------
# supplementary / distractor tools – included to raise the reasoning bar
# ---------------------------------------------------------------------------


@smol_tool
def list_year_labels_tool() -> List[str]:
    """List every year label present in the dataset (sorted).

    Returns:
        A sorted list of year-label strings.
    """
    return list_year_labels()


@smol_tool
def get_commitment_types_tool() -> List[str]:
    """Return all distinct ``commitment_type`` values stored in the database.

    Returns:
        A list of commitment-type strings (e.g. ["bonus", "minimum", "royalty"]).
    """
    return get_commitment_types()


@smol_tool
def get_commitment_amount_by_type_tool(year_label: str, commitment_type: str) -> int:
    """Generic accessor for a specific ``year_label`` & ``commitment_type`` pair.

    Args:
        year_label: Year label to query (e.g. "2019").
        commitment_type: Type of commitment (e.g. "bonus", "minimum").

    Returns:
        Commitment amount in whole U.S. dollars.
    """
    return get_commitment_amount_by_type(year_label, commitment_type)


@smol_tool
def get_marketing_categories_tool() -> List[str]:
    """Return marketing categories tracked in the database (irrelevant to answer).

    Returns:
        A list of category names stored in ``marketing_categories`` table.
    """
    return get_marketing_categories()


@smol_tool
def get_bonus_commitment_amount_for_year_tool(year_label: str) -> int:
    """Return the *bonus* commitment amount for a given year.

    Args:
        year_label: Year label to query (e.g. "2018").

    Returns:
        Bonus commitment amount in whole U.S. dollars (0 if none).
    """
    return get_bonus_commitment_amount_for_year(year_label)


# ---------------------------------------------------------------------------
# helper – assemble a ToolCallingAgent wired to the above wrappers
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Chat-model identifier (default: ``gpt-3.5-turbo-0613``).
        api_key: Provider API key (if required).
        api_base: Optional base URL override.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tools = [
        get_minimum_commitment_amount_for_year_tool,
        get_total_minimum_sponsorship_commitments_tool,
        calculate_percentage_whole_tool,
        # supplementary tools – noise
        list_year_labels_tool,
        get_commitment_types_tool,
        get_commitment_amount_by_type_tool,
        get_marketing_categories_tool,
        get_bonus_commitment_amount_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the sponsorship-percentage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Override base URL for the chat model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # ``run_result`` is an EmbeddedResult when return_full_result=True.
    if hasattr(run_result, "output"):
        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "output": run_result.output,
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
        }
    else:  # Fallback – run_result is plain string
        final_answer = str(run_result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
