from typing import Any

import pytest
from botocore.stub import ANY, Stubber

from exceptions import StartFailedError
from schemas import LoadTest
from services import LoadStarterService
from tests.payloads import FUNCTION, QUEUED

LAMBDA_RUN = {
    "FunctionName": FUNCTION,
    "InvocationType": "Event",
    "Payload": ANY,
}


def test_every_copy_gets_its_index_and_the_shared_run(
    starter: LoadStarterService,
    lambda_stub: Stubber,
    invocations: list[dict[str, Any]],
) -> None:
    for _ in range(3):
        lambda_stub.add_response("invoke", QUEUED, LAMBDA_RUN)

    run = starter.execute(
        load=LoadTest(workers=3, concurrency=20, stream=True)
    )

    assert run.workers == 3
    assert run.clients == 60
    assert [payload["worker_index"] for payload in invocations] == [0, 1, 2]
    assert {payload["run_id"] for payload in invocations} == {run.run_id}
    assert all(payload["concurrency"] == 20 for payload in invocations)
    assert all(payload["stream"] is True for payload in invocations)
    assert "workers" not in invocations[0]


def test_each_load_test_gets_its_own_run(
    starter: LoadStarterService, lambda_stub: Stubber
) -> None:
    lambda_stub.add_response("invoke", QUEUED)
    lambda_stub.add_response("invoke", QUEUED)

    first = starter.execute(load=LoadTest(workers=1))
    second = starter.execute(load=LoadTest(workers=1))

    assert first.run_id != second.run_id


def test_a_refused_copy_names_the_run_already_started(
    starter: LoadStarterService,
    lambda_stub: Stubber,
    invocations: list[dict[str, Any]],
) -> None:
    lambda_stub.add_response("invoke", QUEUED)
    lambda_stub.add_response("invoke", QUEUED)
    lambda_stub.add_client_error(
        "invoke", service_error_code="TooManyRequestsException"
    )

    with pytest.raises(StartFailedError) as failed:
        starter.execute(load=LoadTest(workers=3))

    assert failed.value.started == 2
    assert failed.value.run_id == invocations[0]["run_id"]
