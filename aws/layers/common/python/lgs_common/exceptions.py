from typing import final


@final
class QueryFailedError(Exception):
    """Logs Insights ended the query without its rows."""

    def __init__(self, query_id: str, status: str) -> None:
        super().__init__(f"query {query_id} ended as {status}")
        self.query_id = query_id
        self.status = status
