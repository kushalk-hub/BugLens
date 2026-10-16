"""Tests for test command allowlist validator."""


from code_intelligence.test_runner.allowlist import validate_test_command


def test_allowlist_valid_pytest_commands():
    """Valid pytest commands with allowed flags should pass."""
    # Basic pytest commands
    assert validate_test_command("pytest sample_repo/tests -v") == (True, "")
    assert validate_test_command("pytest sample_repo/tests/test_blueprints.py -q") == (True, "")
    assert validate_test_command("pytest --collect-only") == (True, "")
    assert validate_test_command("pytest -x --tb=short sample_repo/tests") == (True, "")
    assert validate_test_command("pytest -k test_blueprint sample_repo/tests") == (True, "")
    assert validate_test_command("pytest sample_repo/tests --tb=line") == (True, "")


def test_allowlist_rejects_invalid_commands():
    """Non-pytest, dangerous flags, shell metacharacters should be rejected."""
    # Non-pytest commands
    assert validate_test_command("python -c 'import os; os.system(\"rm -rf /\")'")[0] is False
    assert validate_test_command("rm -rf /")[0] is False
    assert validate_test_command("ls -la")[0] is False
    
    # Shell metacharacters
    assert validate_test_command("pytest; cat /etc/passwd")[0] is False
    assert validate_test_command("pytest && cat /etc/passwd")[0] is False
    assert validate_test_command("pytest | cat")[0] is False
    assert validate_test_command("pytest || cat")[0] is False
    assert validate_test_command("pytest > /tmp/out")[0] is False
    assert validate_test_command("pytest < /tmp/in")[0] is False
    assert validate_test_command("pytest `cat /etc/passwd`")[0] is False
    assert validate_test_command("pytest $(cat /etc/passwd)")[0] is False


def test_allowlist_rejects_path_traversal():
    """Path traversal attempts should be rejected."""
    assert validate_test_command("pytest ../../../etc/passwd")[0] is False
    assert validate_test_command("pytest ../outside")[0] is False
    assert validate_test_command("pytest ../../etc")[0] is False
    assert validate_test_command("pytest ..\\..\\windows")[0] is False
    assert validate_test_command("pytest C:\\Windows")[0] is False
    assert validate_test_command("pytest /tmp/malicious")[0] is False
    assert validate_test_command("pytest /etc/passwd")[0] is False
    assert validate_test_command("pytest ~")[0] is False


def test_allowlist_rejects_dangerous_flags():
    """Dangerous pytest flags should be rejected."""
    assert validate_test_command("pytest --import=os")[0] is False
    assert validate_test_command("pytest --exec=code")[0] is False
    assert validate_test_command("pytest --setup-plan")[0] is False
    assert validate_test_command("pytest --pythonw")[0] is False


def test_allowlist_rejects_shell_injection():
    """Shell injection patterns should be rejected."""
    assert validate_test_command("pytest; cat /etc/passwd")[0] is False
    assert validate_test_command("pytest && cat /etc/passwd")[0] is False
    assert validate_test_command("pytest || cat")[0] is False
    assert validate_test_command("pytest | cat")[0] is False
    assert validate_test_command("pytest || cat")[0] is False
    assert validate_test_command("pytest > /tmp/out")[0] is False
    assert validate_test_command("pytest < /tmp/in")[0] is False


def test_allowlist_valid_commands_return_true_with_empty_error():
    """Valid commands return (True, '')."""
    valid, error = validate_test_command("pytest sample_repo/tests -v")
    assert valid is True
    assert error == ""

    valid, error = validate_test_command("pytest sample_repo/tests/test_blueprints.py -q")
    assert valid is True
    assert error == ""


def test_allowlist_invalid_commands_return_false_with_error():
    """Invalid commands return (False, error_message)."""
    valid, error = validate_test_command("rm -rf /")
    assert valid is False
    assert isinstance(error, str)
    assert len(error) > 0

    valid, error = validate_test_command("pytest; cat /etc/passwd")
    assert valid is False
    assert isinstance(error, str)
    assert len(error) > 0