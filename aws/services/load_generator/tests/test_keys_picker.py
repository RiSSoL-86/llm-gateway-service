import pytest

from exceptions import NoKeysError
from services import KeysPickerService
from tests.payloads import KEYS_BUCKET, KEYS_OBJECT, SECRET_KEYS, FakeS3


def test_workers_take_the_keys_one_after_another(
    keys_picker: KeysPickerService, s3_client: FakeS3
) -> None:
    first = keys_picker.execute(worker_index=0, concurrency=2)
    second = keys_picker.execute(worker_index=1, concurrency=2)

    assert first == [SECRET_KEYS[0], SECRET_KEYS[1]]
    assert second == [SECRET_KEYS[2], SECRET_KEYS[0]]
    assert s3_client.read == [(KEYS_BUCKET, KEYS_OBJECT)] * 2


def test_blank_lines_are_skipped(
    keys_picker: KeysPickerService, s3_client: FakeS3
) -> None:
    s3_client.content = b"\n sk-test-1 \r\n\n"

    assert keys_picker.execute(worker_index=0, concurrency=2) == [
        "sk-test-1",
        "sk-test-1",
    ]


def test_no_keys_stops_the_worker(
    keys_picker: KeysPickerService, s3_client: FakeS3
) -> None:
    s3_client.content = b"\n\n"

    with pytest.raises(NoKeysError):
        keys_picker.execute(worker_index=0, concurrency=1)


def test_the_keys_are_not_logged(
    keys_picker: KeysPickerService, caplog: pytest.LogCaptureFixture
) -> None:
    keys_picker.execute(worker_index=0, concurrency=3)

    assert caplog.messages == ["Keys picked"]
    logged = str([record.__dict__ for record in caplog.records])
    assert all(key not in logged for key in SECRET_KEYS)


def test_a_byte_order_mark_is_not_part_of_the_first_key(
    keys_picker: KeysPickerService, s3_client: FakeS3
) -> None:
    s3_client.content = b"\xef\xbb\xbfsk-test-1\n"

    assert keys_picker.execute(worker_index=0, concurrency=1) == ["sk-test-1"]
