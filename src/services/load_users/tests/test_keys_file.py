from collections.abc import Iterator

import pytest
from botocore.stub import Stubber

from services.load_users.keys_file import KeysFile
from services.load_users.tests.helpers import BUCKET, KEY


@pytest.fixture
def keys_file() -> KeysFile:
    return KeysFile()


@pytest.fixture
def s3_stub(keys_file: KeysFile) -> Iterator[Stubber]:
    with Stubber(keys_file.client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


async def test_the_keys_go_one_per_line_and_not_to_the_logs(
    keys_file: KeysFile, s3_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    s3_stub.add_response(
        method="put_object",
        service_response={},
        expected_params={
            "Bucket": BUCKET,
            "Key": KEY,
            "Body": b"sk-gw-one\nsk-gw-two\n",
            "ContentType": "text/plain; charset=utf-8",
        },
    )

    await keys_file.put(
        bucket=BUCKET, key=KEY, keys=["sk-gw-one", "sk-gw-two"]
    )

    assert "sk-gw-one" not in str([vars(record) for record in caplog.records])


async def test_the_file_is_deleted(
    keys_file: KeysFile, s3_stub: Stubber
) -> None:
    s3_stub.add_response(
        method="delete_object",
        service_response={},
        expected_params={"Bucket": BUCKET, "Key": KEY},
    )

    await keys_file.delete(bucket=BUCKET, key=KEY)
