"""OpenAPI preprocessing hooks for the canonical versioned API surface."""


def include_canonical_api_paths(endpoints):
    """Document /api/v1 routes while keeping legacy /api aliases operational."""

    return [
        endpoint
        for endpoint in endpoints
        if not endpoint[0].startswith("/api/")
        or endpoint[0].startswith("/api/v1/")
    ]
