from collections.abc import Sequence

from django.core.exceptions import ObjectDoesNotExist
from django.db import models


class BaseRepository[ModelT: models.Model, PrimaryKeyT]:
    """Basic asynchronous CRUD operations for a Django model."""

    model: type[ModelT]

    async def get(self, primary_key: PrimaryKeyT) -> ModelT | None:
        """Return a model instance by its primary key or None."""
        try:
            return await self.model.objects.aget(  # type: ignore[no-any-return, attr-defined]
                pk=primary_key,
            )
        except ObjectDoesNotExist:
            return None

    @staticmethod
    async def create(instance: ModelT) -> ModelT:
        """Persist a new model instance."""
        await instance.asave(force_insert=True)
        return instance

    @staticmethod
    async def save(instance: ModelT, fields: Sequence[str]) -> ModelT:
        """Persist the named fields of an instance that already exists."""
        await instance.asave(update_fields=fields)
        return instance

    async def delete(self, primary_key: PrimaryKeyT) -> None:
        """Delete a model instance identified by its primary key."""
        instance = await self.get(primary_key=primary_key)
        if instance is not None:
            await instance.adelete()
