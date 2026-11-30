from pydantic import BaseModel


class ShellInvocation(BaseModel):
    """State and output of a shell command on one instance."""

    status: str
    stdout: str
    stderr: str
