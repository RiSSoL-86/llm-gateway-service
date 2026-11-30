from collections.abc import Mapping
from http import HTTPMethod
from typing import TYPE_CHECKING, final, override

from apps.common.services.base import BaseService
from services.open_router.constants import EMBEDDING_MODELS_PATH
from services.proxy.schemas import ProxyMetrics
from services.proxy.services.proxy import ProxyService

if TYPE_CHECKING:
    from django.http import HttpResponse, StreamingHttpResponse

    from apps.api_keys.schemas import KeyUser


@final
class EmbeddingModelsService(BaseService):
    """Proxy the embedding model list request to OpenRouter."""

    def __init__(self) -> None:
        """Take the proxy to OpenRouter."""
        self.proxy = ProxyService()

    @override
    async def execute(
        self,
        key_user: KeyUser,
        query: str,
        headers: Mapping[str, str],
    ) -> HttpResponse | StreamingHttpResponse:
        """Ask OpenRouter for its embedding models, page by page."""
        metrics = ProxyMetrics(
            user_id=key_user.user_id,
            load_test=key_user.is_load_test,
            endpoint=EMBEDDING_MODELS_PATH,
            model=None,
            stream=False,
            request_bytes=0,
        )
        return await self.proxy.execute(
            method=HTTPMethod.GET,
            path=EMBEDDING_MODELS_PATH,
            query=query,
            body=b"",
            headers=headers,
            metrics=metrics,
        )
