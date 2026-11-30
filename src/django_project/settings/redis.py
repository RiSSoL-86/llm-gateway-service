from django_project.settings import env

REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
