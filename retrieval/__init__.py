"""BugLens retrieval package.

Public entry point::

    from retrieval.hybrid_search.search import search_history

Owns the PostgreSQL + pgvector data layer, embeddings, indexing, hybrid
search (semantic + keyword + fuzzy with RRF), integrations and webhooks.
"""
