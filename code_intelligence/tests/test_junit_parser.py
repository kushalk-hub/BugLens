"""Test JUnit XML parser for per-test outcomes."""

from pathlib import Path


def test_junit_parser_extracts_per_test_status(tmp_path: Path):
    from code_intelligence.test_runner.junit_parser import parse_junit_xml
    from code_intelligence.test_runner.junit_parser import TestOutcomeDetail
    xml = """<testsuite>
      <testcase classname="tests.test_blueprints" name="test_a" time="0.01"/>
      <testcase classname="tests.test_blueprints" name="test_b" time="0.02"><failure message="boom"/></testcase>
      <testcase classname="tests.test_blueprints" name="test_c" time="0.00"><skipped/></testcase>
    </testsuite>"""
    p = tmp_path / "junit.xml"
    p.write_text(xml)
    out = parse_junit_xml(str(p))
    assert [(t.node_id, t.status) for t in out] == [
        ("tests.test_blueprints::test_a", "passed"),
        ("tests.test_blueprints::test_b", "failed"),
        ("tests.test_blueprints::test_c", "skipped"),
    ]
    # Check all fields
    assert out[0].duration_ms == 10
    assert out[1].message == "boom"