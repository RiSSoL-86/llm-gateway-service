from collections.abc import Mapping
from typing import Any, final, override

from asgiref.sync import sync_to_async
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from apps.common.services.base import BaseService
from services.registration.email.constants import HTML_BODY, SUBJECT, TEXT_BODY


@final
class SendEmailService(BaseService):
    """Send one email made from the `templates/emails/<name>/` files."""

    @override
    async def execute(
        self,
        template: str,
        recipients: list[str],
        context: Mapping[str, Any],
    ) -> None:
        """Render the subject and bodies, send by `EMAIL_BACKEND`."""
        subject = self._render(
            template=template, part=SUBJECT, context=context
        )
        message = EmailMultiAlternatives(
            subject=subject.strip(),
            body=self._render(
                template=template, part=TEXT_BODY, context=context
            ),
            to=recipients,
        )
        message.attach_alternative(
            content=self._render(
                template=template, part=HTML_BODY, context=context
            ),
            mimetype="text/html",
        )
        await sync_to_async(func=message.send, thread_sensitive=False)()

    @staticmethod
    def _render(template: str, part: str, context: Mapping[str, Any]) -> str:
        return render_to_string(
            template_name=f"emails/{template}/{part}", context=dict(context)
        )
