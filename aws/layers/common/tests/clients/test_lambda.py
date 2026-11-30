import json

import pytest
from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from lgs_common.clients import LgsLambdaClient
from tests.payloads import FUNCTION_NAME

PAYLOAD = {"run_id": "test-run", "worker_index": 0}


def test_the_lambda_is_queued_without_waiting(lambda_stub: Stubber) -> None:
    lambda_stub.add_response(
        method="invoke",
        service_response={"StatusCode": 202},
        expected_params={
            "FunctionName": FUNCTION_NAME,
            "InvocationType": "Event",
            "Payload": json.dumps(PAYLOAD).encode(),
        },
    )

    LgsLambdaClient(logger=Logger(service="tests")).invoke_async(
        function_name=FUNCTION_NAME, payload=PAYLOAD
    )


def test_a_refused_invoke_is_logged_and_raises(
    lambda_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    lambda_stub.add_client_error(
        method="invoke", service_error_code="TooManyRequestsException"
    )

    with pytest.raises(ClientError):
        LgsLambdaClient(logger=Logger(service="tests")).invoke_async(
            function_name=FUNCTION_NAME, payload=PAYLOAD
        )

    assert any(
        record.message == "Lambda invoke failed" for record in caplog.records
    )
