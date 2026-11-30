from dmr.routing import Router, path

from services.api.auth.controllers import KeyCodeController, KeysController

router = Router(
    prefix="v1/",
    urls=[
        path(
            "auth/keys/code",
            KeyCodeController.as_view(),
            name="code",
        ),
        path(
            "auth/keys",
            KeysController.as_view(),
            name="keys",
        ),
    ],
)
