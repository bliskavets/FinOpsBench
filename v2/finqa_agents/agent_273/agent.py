import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_entity_id,
    resolve_date_id,
    fetch_cumulative_return_by_ids,
    is_first_value_greater,
    list_all_indices,
    fetch_average_transaction_price,
)

# ---------------------------------------------------------------------------
#  Wrap each helper with @tool so smolagents can expose it to the LLM
# ---------------------------------------------------------------------------


@tool
def resolve_entity_id_tool(entity_name: str) -> int:
    """Return the internal identifier for a company or index.

    Args:
        entity_name: Human-readable name such as "apple inc ." or
            "s&p information technology index".

    Returns:
        The integer primary key used in the synthetic database.
    """
    return resolve_entity_id(entity_name)


@tool
def resolve_date_id_tool(date_label: str) -> int:
    """Return the internal identifier for a fiscal date label.

    Args:
        date_label: Fiscal date label stored in the database, e.g. "september2018".

    Returns:
        The integer primary key corresponding to the given date label.
    """
    return resolve_date_id(date_label)


@tool
def fetch_cumulative_return_by_ids_tool(entity_id: int, date_id: int) -> float:
    """Retrieve the cumulative total shareholder return for the given IDs.

    Args:
        entity_id: Internal identifier of the entity (via ``resolve_entity_id``).
        date_id: Internal identifier of the date (via ``resolve_date_id``).

    Returns:
        The cumulative return value as a float.
    """
    return fetch_cumulative_return_by_ids(entity_id, date_id)


@tool
def is_first_value_greater_tool(first_value: float, second_value: float) -> bool:
    """Compare two numbers and state if the first is strictly greater.

    Args:
        first_value: The first numeric value.
        second_value: The second numeric value.

    Returns:
        ``True`` if ``first_value`` > ``second_value`` else ``False``.
    """
    return is_first_value_greater(first_value, second_value)


# --- Optional / distraction tools --------------------------------------------------


@tool
def list_all_indices_tool() -> List[str]:
    """Return the names of all index-type entities in the database."""
    return list_all_indices()


@tool
def fetch_average_transaction_price_tool(entity_name: str, year: int) -> float:
    """Return the (synthetic) average equity-transaction price for an entity.

    Args:
        entity_name: Human-readable entity name.
        year: Four-digit calendar year.
    """
    return fetch_average_transaction_price(entity_name, year)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to all exposed tools."""

    toolset = [
        resolve_entity_id_tool,
        resolve_date_id_tool,
        fetch_cumulative_return_by_ids_tool,
        is_first_value_greater_tool,
        # distractors
        list_all_indices_tool,
        fetch_average_transaction_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,        # plenty for a 3–4 hop chain
        verbosity_level=20,  # include reasoning steps for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def _serialize_messages(messages):
    """Convert ChatMessage objects to JSON-serialisable structures."""
    serialised = []
    for m in messages:
        # attempt to access `role` / `content`, otherwise fallback to str()
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
        else:
            # last resort – string representation
            serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401
    """Run the LLM agent and save both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the Apple-vs-S&P-IT agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the full reasoning trace")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialize_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
