import json
import random
from pathlib import Path
import numpy as np
from llama_index.llms.openai import OpenAI
from llama_index.core.prompts import RichPromptTemplate
from llama_index.embeddings.ollama import OllamaEmbedding
from pydantic import BaseModel, Field
from typing import List, Optional

from finopsbench_v1.core import BaseConfig, get_config

PROMPT = """## Task
You are a financial expert in business fincances and audit. Study the sample query users gave to
a financial AI system and output 20 new queries a different user in a different situation could
give to the same AI system. Do not output the original query.

## Query
{{question}}

## Output format
Output JSON like this:
[
  {
    "user_role": "... what is the role of the user who would ask a query ..."
    "query": "..."
  }, ...
]
"""


class MakeQueriesConfig(BaseConfig):
    seeds: Path = Field(default_factory=lambda: Path("seed-queries.jsonl"), description="The filename of the seeds to use for the queries")
    num_queries: int = 1000
    similarity_threshold: float = 0.9


class Query(BaseModel):
    user_role: str
    query: str


class QueryAnalysis(BaseModel):
    """Result of analyzing a query's similarity to stored queries."""
    is_too_similar: bool
    most_similar_query: Optional[str]
    similarity_score: float
    embedding: Optional[List[float]]


class SimilarityFilter:
    def __init__(self, similarity_threshold: float = 0.9):
        """
        Initialize the similarity filter with Ollama embeddings.

        Args:
            similarity_threshold: Threshold above which queries are considered too similar
        """
        self.similarity_threshold = similarity_threshold
        self.embedder = OllamaEmbedding(model_name="nomic-embed-text")
        self.stored_queries: List[str] = []
        self.stored_embeddings: List[List[float]] = []

    def analyze_query(self, query: str) -> QueryAnalysis:
        """
        Analyze a query's similarity to stored queries in a single pass.

        Computes the embedding once and returns all needed information for decision-making.

        Returns:
            QueryAnalysis object with similarity information and computed embedding
        """
        try:
            query_embedding = self.embedder.get_text_embedding(query)

            if not self.stored_embeddings:
                return QueryAnalysis(
                    is_too_similar=False,
                    most_similar_query=None,
                    similarity_score=0.0,
                    embedding=query_embedding
                )

            # Calculate cosine similarities
            similarities = [
                self._cosine_similarity(query_embedding, stored_embedding)
                for stored_embedding in self.stored_embeddings
            ]

            # Find the maximum similarity
            max_similarity_idx = np.argmax(similarities)
            max_similarity = similarities[max_similarity_idx]
            most_similar_query = self.stored_queries[max_similarity_idx]

            return QueryAnalysis(
                is_too_similar=max_similarity > self.similarity_threshold,
                most_similar_query=most_similar_query,
                similarity_score=max_similarity,
                embedding=query_embedding
            )
        except Exception as e:
            print(f"Warning: Failed to analyze query '{query[:50]}...': {e}")
            return QueryAnalysis(
                is_too_similar=False,
                most_similar_query=None,
                similarity_score=0.0,
                embedding=None
            )

    def add_query(self, query: str, embedding: Optional[List[float]] = None) -> None:
        """
        Add a new query to the stored embeddings.

        Args:
            query: The query text to add
            embedding: Optional pre-computed embedding. If not provided, it will be computed.
                      Use the embedding from analyze_query() to avoid double-embedding.
        """
        try:
            if embedding is None:
                embedding = self.embedder.get_text_embedding(query)
            self.stored_queries.append(query)
            self.stored_embeddings.append(embedding)
        except Exception as e:
            print(f"Warning: Failed to add query '{query[:50]}...': {e}")

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        a_np = np.array(a)
        b_np = np.array(b)

        dot_product = np.dot(a_np, b_np)
        norm_a = np.linalg.norm(a_np)
        norm_b = np.linalg.norm(b_np)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)


def make_queries(llm: OpenAI, seed: str) -> List[Query]:
    try:
        queries = llm.predict(RichPromptTemplate(PROMPT), question=seed)
        queries = [Query.model_validate(query) for query in json.loads(queries)]
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error: {e}")
        return []
    return queries


if __name__ == "__main__":
    config, done_queries = get_config("01_make_queries", "01_queries.jsonl", "01_queries.jsonl", MakeQueriesConfig)
    llm = OpenAI(model=config.model, temperature=1, max_tokens=10000)

    # Initialize similarity filter
    similarity_filter = SimilarityFilter(similarity_threshold=config.similarity_threshold)

    seeds = []
    with config.seeds.open("r") as f:
        for line in f:
            seed = json.loads(line)
            seeds.append(seed["question"])

    created = len(done_queries)
    with config.output_path.open("a") as f:
        while created < config.num_queries:
            with config.instr.start_span(name="make-queries") as span:
                seed = random.choice(seeds)
                span.tag_with_query(seed)
                queries = make_queries(llm, seed)
                span.tag_with_output(queries)

            for query in queries:
                # Check if query is too similar to existing ones
                analysis_result = similarity_filter.analyze_query(query.query)
                if analysis_result.is_too_similar:
                    print(f"Skipping similar query (similarity: {analysis_result.similarity_score:.3f}):")
                    print(query.query)
                    print(analysis_result.most_similar_query)
                    print()
                    continue

                # Add to similarity filter and save
                similarity_filter.add_query(query.query, analysis_result.embedding)
                f.write(query.model_dump_json() + "\n")
                created += 1

                if created >= config.num_queries:
                    break

            print(f"Created {created} queries")
