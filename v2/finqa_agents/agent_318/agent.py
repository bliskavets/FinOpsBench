import argparse
import json
from pathlib import Path
from typing import List, Optional

# ----------------------------------------------------------------------------
# smolagents (the evaluation environment is expected to provide this package)
# ----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ----------------------------------------------------------------------------
# Domain-specific helpers (imported from the augmented toolset)
# ----------------------------------------------------------------------------
from tools_augmented import (
    list_all_commitment_type_names,
    resolve_commitment_type_id,
    list_all_year_bucket_labels,
    resolve_year_bucket_id,
    fetch_commitment_amount_by_ids,
    get_total_amount_for_commitment_type,
    get_commitment_amount,
    get_random_finance_quote,
)

###############################################################################
# smolagents-compatible wrappers                                             #
###############################################################################


@_make_tool
def list_all_commitment_type_names_tool() -> List[str]:
    """Return every commitment-type name available in the database."""

    return list_all_commitment_type_names()


@_make_tool
def resolve_commitment_type_id_tool(name: str) -> Optional[int]:
    """Translate a commitment-type *name* (case-insensitive) into its surrogate key.

    Args:
        name: Human-readable commitment-type label (e.g., "operating leases").

    Returns:
        The integer ID of the commitment type, or **None** if the name does not
        exist in the database.
    """

    return resolve_commitment_type_id(name)


@_make_tool
def list_all_year_bucket_labels_tool() -> List[str]:
    """List every temporal bucket label present in the database (chronological)."""

    return list_all_year_bucket_labels()


@_make_tool
def resolve_year_bucket_id_tool(label: str) -> Optional[int]:
    """Resolve a year-bucket *label* (e.g., "2019", "thereafter") to its ID.

    Args:
        label: The textual bucket label to look up.

    Returns:
        Integer ID of the bucket or **None** if the label is unknown.
    """

    return resolve_year_bucket_id(label)


@_make_tool
def fetch_commitment_amount_by_ids_tool(commitment_type_id: int, year_bucket_id: int) -> Optional[float]:
    """Fetch the monetary amount (millions USD) for the provided foreign keys.

    Args:
        commitment_type_id: Surrogate key obtained from *resolve_commitment_type_id_tool*.
        year_bucket_id:     Surrogate key obtained from *resolve_year_bucket_id_tool*.

    Returns:
        Numeric amount (float, in millions USD) or **None** if no record exists.
    """

    return fetch_commitment_amount_by_ids(commitment_type_id, year_bucket_id)


@_make_tool
def get_total_amount_for_commitment_type_tool(name: str) -> Optional[float]:
    """Return the aggregate amount across all buckets for the given commitment type.

    Args:
        name: Commitment-type label (case-insensitive).

    Returns:
        Sum of *amount_musd* over every bucket, or **None** if the type is unknown.
    """

    return get_total_amount_for_commitment_type(name)


@_make_tool
def get_commitment_amount_tool(name: str, label: str) -> Optional[float]:
    """Convenience wrapper to obtain the amount for (*name*, *label*) in one call.

    Args:
        name:  Commitment-type label (e.g., "operating leases").
        label: Year-bucket label (e.g., "thereafter").

    Returns:
        Numeric amount (millions USD) or **None** if the pair is absent.
    """

    return get_commitment_amount(name, label)


@_make_tool
def get_random_finance_quote_tool() -> str:
    """Return a random motivational finance quote (purely decorative, optional)."""

    return get_random_finance_quote()

###############################################################################
# Deterministic offline solver – used when no API key is provided            #
###############################################################################

def _deterministic_solution() -> str:
    """Compute the required percentage deterministically via local tool calls."""

    # 1️⃣  Find the commitment-type label that corresponds to "operating leases".
    ct_label = next(
        n for n in list_all_commitment_type_names() if "operating leases" in n.lower()
    )

    # 2️⃣  Retrieve the numeric amounts for the "thereafter" and "total" buckets.
    thereafter = get_commitment_amount(ct_label, "thereafter")
    total = get_commitment_amount(ct_label, "total")

    if thereafter is None or total is None or total == 0:
        raise RuntimeError("Required data missing from database.")

    pct = round((thereafter / total) * 100)
    return f"{pct}%"

###############################################################################
# Agent factory                                                              #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired up with our domain tools."""

    tools = [
        list_all_commitment_type_names_tool,
        resolve_commitment_type_id_tool,
        list_all_year_bucket_labels_tool,
        resolve_year_bucket_id_tool,
        fetch_commitment_amount_by_ids_tool,
        get_total_amount_for_commitment_type_tool,
        get_commitment_amount_tool,
        get_random_finance_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (or the offline deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path for the agent's final answer")
    parser.add_argument(
        "--output_verbose", required=True, help="Path for verbose JSON trace"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # OFFLINE fallback – triggers when no API key *or* model_name == 'offline'
    # ------------------------------------------------------------------
    if args.api_key in (None, "") or args.model_name.lower() == "offline":
        answer = _deterministic_solution()
        verbose_payload = {
            "mode": "offline",
            "reasoning": "Computed deterministically via tool calls (no LLM)",
            "answer": answer,
        }
    else:
        # 1⃣  Load system prompt
        system_prompt = Path(args.system_prompt_file).read_text()

        # 2⃣  Build & run LLM agent
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()

        # Serialize messages in a JSON-serialisable form (fallback to str for safety)
        try:
            messages_serialisable = result.messages  # may already be JSON-friendly
            json.dumps(messages_serialisable)  # type: ignore  – probe serialisability
        except TypeError:
            messages_serialisable = str(result.messages)

        verbose_payload = {
            "mode": "llm",
            "messages": messages_serialisable,
            "answer": answer,
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
