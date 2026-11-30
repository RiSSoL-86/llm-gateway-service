import io

import pytest
from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from botocore.response import StreamingBody
from botocore.stub import Stubber

from lgs_common.clients import LgsS3Client
from tests.payloads import BUCKET, KEY, SECRET_KEYS


def test_the_object_is_read_and_its_content_not_logged(
    s3_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    s3_stub.add_response(
        method="get_object",
        service_response={
            "Body": StreamingBody(io.BytesIO(SECRET_KEYS), len(SECRET_KEYS))
        },
        expected_params={"Bucket": BUCKET, "Key": KEY},
    )

    content = LgsS3Client(logger=Logger(service="tests")).get_object(
        bucket=BUCKET, key=KEY
    )

    assert content == SECRET_KEYS
    logged = next(
        record
        for record in caplog.records
        if record.message == "S3 object read"
    )
    assert logged.size == len(SECRET_KEYS)  # type: ignore[attr-defined]
    assert "sk-test-secret" not in str(vars(logged))


def test_a_failed_read_is_logged_and_raises(
    s3_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    s3_stub.add_client_error(
        method="get_object",
        service_error_code="NoSuchKey",
        expected_params={"Bucket": BUCKET, "Key": KEY},
    )

    with pytest.raises(ClientError):
        LgsS3Client(logger=Logger(service="tests")).get_object(
            bucket=BUCKET, key=KEY
        )

    assert any(record.message == "S3 read failed" for record in caplog.records)
