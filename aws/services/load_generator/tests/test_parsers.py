import pytest

from parsers import has_token


@pytest.mark.parametrize(
    argnames="line",
    argvalues=[
        'data: {"choices":[{"delta":{"content":"Hi"}}]}',
        'data: {"choices":[{"delta":{"content":"","reasoning":"Hm"}}]}',
    ],
)
def test_text_or_reasoning_is_a_token(line: str) -> None:
    assert has_token(line=line)


@pytest.mark.parametrize(
    argnames="line",
    argvalues=[
        'data: {"choices":[{"delta":{"role":"assistant","content":""}}]}',
        'data: {"choices":[]}',
        "data: [DONE]",
        ": OPENROUTER PROCESSING",
        "",
    ],
)
def test_role_comments_and_the_end_are_not_tokens(line: str) -> None:
    assert not has_token(line=line)
