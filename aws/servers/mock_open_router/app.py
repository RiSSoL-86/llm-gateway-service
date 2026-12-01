from http import HTTPStatus

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse
from starlette.routing import Route

from constants import CHAT_COMPLETIONS_PATH, EVENT_STREAM, INVALID_REQUEST
from schemas import ChatRequest, ErrorDetail, ErrorResponse
from services import (
    AnswerPlannerService,
    CompleteAnswerService,
    StreamAnswerService,
)


async def chat_completions(request: Request) -> Response:
    """Answer like OpenRouter: a JSON body or a stream of events."""
    body = await request.body()
    try:
        chat = ChatRequest.model_validate_json(json_data=body)
    except ValidationError:
        error = ErrorResponse(
            error=ErrorDetail(
                code=HTTPStatus.BAD_REQUEST, message=INVALID_REQUEST
            )
        )
        return Response(
            content=error.model_dump_json(),
            status_code=HTTPStatus.BAD_REQUEST,
            media_type="application/json",
        )
    plan = AnswerPlannerService().execute(chat=chat, prompt_bytes=len(body))
    if chat.stream:
        return StreamingResponse(
            content=StreamAnswerService().execute(plan=plan),
            media_type=EVENT_STREAM,
            headers={"Cache-Control": "no-cache"},
        )
    return Response(
        content=await CompleteAnswerService().execute(plan=plan),
        media_type="application/json",
    )


app = Starlette(
    routes=[
        Route(
            path=CHAT_COMPLETIONS_PATH,
            endpoint=chat_completions,
            methods=["POST"],
        )
    ]
)
