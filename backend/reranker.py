"""Cross-encoder reranker for RAG retrieval.

Optional stage: vector recall (top_k * candidates) -> cross-encoder rerank -> top_k.
Falls back to the original vector order when the model cannot be loaded.
"""

import logging
from typing import List, Dict, Any, Optional

from .config import settings

logger = logging.getLogger(__name__)

_model_cache: Dict[str, Any] = {}


def _load_cross_encoder(model_name: str):
    """Lazily load and cache a sentence-transformers CrossEncoder."""
    if model_name in _model_cache:
        return _model_cache[model_name]

    from sentence_transformers import CrossEncoder

    logger.info("Loading reranker model: %s", model_name)
    _model_cache[model_name] = CrossEncoder(model_name)
    return _model_cache[model_name]


def rerank(
    query: str,
    chunks: List[Dict[str, Any]],
    top_k: int,
    model_name: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Rerank retrieved chunks by query-chunk relevance.

    Each returned chunk keeps its original fields and gets ``rerank_score``
    (cross-encoder logit, higher is better).
    """
    if not chunks:
        return []

    model_name = model_name or settings.rerank_model
    try:
        model = _load_cross_encoder(model_name)
    except Exception as e:  # model missing / no network / deps absent
        logger.warning("Reranker unavailable (%s): %s. Keeping vector order.", model_name, e)
        return chunks[:top_k]

    pairs = [(query, c.get("content", "")) for c in chunks]
    try:
        scores = model.predict(pairs)
    except Exception as e:
        logger.warning("Rerank predict failed: %s. Keeping vector order.", e)
        return chunks[:top_k]

    ranked = sorted(zip(chunks, scores), key=lambda x: float(x[1]), reverse=True)[:top_k]

    out: List[Dict[str, Any]] = []
    for chunk, score in ranked:
        item = dict(chunk)
        item["rerank_score"] = round(float(score), 4)
        out.append(item)
    return out
