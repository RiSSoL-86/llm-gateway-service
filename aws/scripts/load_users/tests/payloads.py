REGION = "test-region-1"
INSTANCE_PARAMETER = "/test/servers/1/instance-id"
BUCKET_PARAMETER = "/test/load-generator/keys/name"
INSTANCE_ID = "i-0123456789abcdef0"
BUCKET = "test-load-generator-keys"
KEYS_OBJECT = "keys.txt"
COMMAND_ID = "11111111-2222-3333-4444-555555555555"

CREATED = "Created 1000 load test users, keys in s3://test/keys.txt\n"


def parameter(value: str) -> dict[str, dict[str, str]]:
    """SSM answer to a parameter read."""
    return {"Parameter": {"Value": value}}


def invocation(
    status: str, stdout: str = "", stderr: str = ""
) -> dict[str, str]:
    """SSM answer to a command state read."""
    return {
        "Status": status,
        "StandardOutputContent": stdout,
        "StandardErrorContent": stderr,
    }
