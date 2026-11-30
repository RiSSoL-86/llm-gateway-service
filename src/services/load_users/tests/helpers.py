BUCKET = "test-keys-bucket"
KEY = "keys.txt"


class FakeKeysFile:
    """Keeps the keys written instead of S3."""

    def __init__(self) -> None:
        self.files: dict[tuple[str, str], list[str]] = {}
        self.refused = False

    async def put(self, bucket: str, key: str, keys: list[str]) -> None:
        if self.refused:
            raise PermissionError("S3 refused the keys file")
        self.files[bucket, key] = keys

    async def delete(self, bucket: str, key: str) -> None:
        self.files.pop((bucket, key), None)
