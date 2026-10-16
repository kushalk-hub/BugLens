"""Allow only the fixed demo pytest invocation."""
import shlex


ALLOWED = ["pytest", "tests/test_blueprints.py", "-q"]


def validate_command(command: str) -> list[str]:
    tokens = shlex.split(command)
    if tokens != ALLOWED:
        raise ValueError("Test command is not allow-listed")
    return tokens
