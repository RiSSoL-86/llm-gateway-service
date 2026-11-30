import pytest
from django.core.management import CommandError, call_command

from apps.users.models import User
from services.load_users.tests.helpers import BUCKET, KEY, FakeKeysFile


@pytest.fixture
def keys_file(monkeypatch: pytest.MonkeyPatch) -> FakeKeysFile:
    fake = FakeKeysFile()
    for module in ("create", "delete"):
        monkeypatch.setattr(
            f"services.load_users.services.{module}.KeysFile", lambda: fake
        )
    return fake


@pytest.mark.django_db(transaction=True)
def test_create_then_delete(
    keys_file: FakeKeysFile, capsys: pytest.CaptureFixture[str]
) -> None:
    call_command("create_load_users", count=2, bucket=BUCKET, key=KEY)
    assert User.objects.filter(is_load_test=True).count() == 2
    call_command("delete_load_users", bucket=BUCKET, key=KEY)

    output = capsys.readouterr().out
    assert f"Created 2 load test users, keys in s3://{BUCKET}/{KEY}" in output
    assert "Deleted 2 load test users" in output
    assert not User.objects.exists()
    assert "sk-gw-" not in output


@pytest.mark.django_db(transaction=True)
def test_a_count_out_of_range_is_refused(keys_file: FakeKeysFile) -> None:
    with pytest.raises(CommandError, match="--count"):
        call_command("create_load_users", count=0, bucket=BUCKET, key=KEY)

    assert keys_file.files == {}
