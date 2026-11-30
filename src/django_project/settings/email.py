from django_project.settings import ENVIRONMENT, ENVIRONMENT_LOCAL, env

MAILERS = {
    "default": {
        "BACKEND": (
            "django.core.mail.backends.console.EmailBackend"
            if ENVIRONMENT == ENVIRONMENT_LOCAL
            else "django_ses.SESBackend"
        ),
    },
}
DEFAULT_FROM_EMAIL = (
    env("DEFAULT_FROM_EMAIL", default="noreply@localhost")
    if ENVIRONMENT == ENVIRONMENT_LOCAL
    else env("DEFAULT_FROM_EMAIL")
)
AWS_SES_REGION_NAME = env("AWS_SES_REGION_NAME", default="us-east-1")
AWS_SES_AUTO_THROTTLE = None
