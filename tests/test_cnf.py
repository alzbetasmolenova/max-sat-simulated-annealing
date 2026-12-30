import pytest

from maxsat_sa.cnf import CNFError, parse_cnf


def test_simple_header_format():
    cnf = parse_cnf("3 2\n1 -2 0\n2 3 0\n")
    assert cnf.n_vars == 3
    assert cnf.clauses == (((0, True), (1, False)), ((1, True), (2, True)))


def test_dimacs_with_comments_multiline_clause_and_percent():
    text = "c comment\np cnf 3 2\n1 -2\n 0 2 3 0\n%\n0\n"
    cnf = parse_cnf(text)
    assert cnf.n_clauses == 2


def test_header_with_extra_spaces():
    assert parse_cnf("20  1\n1 0\n").n_vars == 20


@pytest.mark.parametrize(
    "text",
    [
        "",  # no header
        "2 1\n1 3 0\n",  # variable out of range
        "2 2\n1 0\n",  # clause count mismatch
        "2 1\n1 2\n",  # unterminated clause
        "2 1\n0\n",  # empty clause
        "2 1\n1 x 0\n",  # garbage
        "p dnf 2 1\n1 0\n",  # wrong format
    ],
)
def test_invalid_input(text):
    with pytest.raises(CNFError):
        parse_cnf(text)
