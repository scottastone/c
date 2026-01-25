import sys
import os
import io
import contextlib
import pytest

# Add parent directory to path so we can import 'c'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import c  # Import the module directly


def run_calc(args):
    """Helper to run the calculator script and return stdout."""
    # args can be a list or a string expression
    if isinstance(args, str):
        # Allow passing "2 + 2" as a single string
        # c.main expects a list of strings for argparse
        args_list = args.split()
    elif isinstance(args, list):
        args_list = args
    else:
        raise ValueError("args must be list or string")

    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        # We catch SystemExit so we can check the output even if it exits with error (e.g. 1)
        try:
            c.main(args_list)
        except SystemExit:
            # Suppress exit so we can verify output
            pass

    return f.getvalue().strip()


# --- Normal Mode Tests (eval) ---


@pytest.mark.parametrize(
    "expr,expected",
    [
        (["2", "+", "2"], "4"),
        (["5", "-", "3"], "2"),
        (["3", "*", "4"], "12"),
        (["10", "/", "2"], "5"),
        (["10", "//", "3"], "3"),
        (["10", "%", "3"], "1"),
        (["2", "**", "3"], "8"),
        (["6", "&", "3"], "2"),
        (["6", "|", "3"], "7"),
        (["6", "^", "3"], "216"),  # Now acts as power
        (["2", "^", "10"], "1024"),
        (["-5"], "-5"),
        (["+5"], "5"),
        (["2", "+", "2", "*", "3"], "8"),  # Order of ops
        (["(2+2)*3"], "12"),  # Parentheses
        (["sqrt(16)"], "4"),  # Math function
        (["sin(0)"], "0"),  # Trig function
        (["pow(2, 3)"], "8"),  # Multi-arg function
        (
            ["abs(-10)"],
            "10",
        ),  # Built-in function available in eval? No, strict math/eval logic.
        # Actually eval allows builtins unless restricted. let's check basic math.
    ],
)
def test_normal_evaluation(expr, expected):
    assert run_calc(expr) == expected


# --- Verbose Mode Tests (VerboseEvaluator) ---


@pytest.mark.parametrize(
    "expr,expected_lines",
    [
        # Binary Ops
        (["-v", "2", "+", "2"], ["2 + 2 = 4"]),
        (["-v", "5", "-", "3"], ["5 - 3 = 2"]),
        (["-v", "3", "*", "4"], ["3 * 4 = 12"]),
        (["-v", "10", "/", "2"], ["10 / 2 = 5"]),
        (["-v", "10", "//", "3"], ["10 // 3 = 3"]),
        (["-v", "10", "%", "3"], ["10 % 3 = 1"]),
        (["-v", "2", "**", "3"], ["2 ** 3 = 8"]),
        (["-v", "6", "&", "3"], ["6 & 3 = 2"]),
        (["-v", "6", "|", "3"], ["6 | 3 = 7"]),
        (["-v", "6", "^", "3"], ["6 ** 3 = 216"]),  # Shows as ** in verbose
        # Unary Ops
        (["-v", "-5"], ["-5 = -5"]),
        (["-v", "+5"], ["+5 = 5"]),
        # Order of Operations
        (["-v", "2", "+", "2", "*", "3"], ["2 * 3 = 6", "2 + 6 = 8"]),
        (["-v", "(", "2", "+", "2", ")", "*", "3"], ["2 + 2 = 4", "4 * 3 = 12"]),
        # Math Functions
        (["-v", "sqrt(16)"], ["sqrt(16) = 4"]),
        (["-v", "pow(2, 3)"], ["pow(2, 3) = 8"]),
        # Complex
        (["-v", "2", "+", "sqrt(16)"], ["sqrt(16) = 4", "2 + 4 = 6"]),
    ],
)
def test_verbose_evaluation(expr, expected_lines):
    output = run_calc(expr)
    for line in expected_lines:
        assert line in output


def test_verbose_unknown_operator():
    # Test that unknown operators print error and exit
    # '>>' (RShift) is not in our supported list
    output = run_calc(["-v", "8", ">>", "2"])
    assert "Error: Unknown operator" in output


def test_verbose_unknown_function():
    output = run_calc(["-v", "foobar(10)"])
    assert "Error: Unknown function: foobar" in output


def test_arg_parsing_extra_args():
    # Test that spaced args are joined correctly
    assert run_calc(["2", "+", "2"]) == "4"
    # Even weird spacing should work now
    assert run_calc(["2", " + ", " 2 "]) == "4"
    assert run_calc(["2", "+", "(", "3", "*", "4", ")"]) == "14"


def test_glob_reconstruction():
    # Simulate shell glob expansion: 2 * 2 -> 2 file1 file2 2
    # We create a fake file 'glob_test_file' to simulate it being in os.listdir
    # We can't easily mock os.listdir in this integration test style without invasive mocking.
    # Instead, let's create a real temporary file.

    test_filename = "test_glob_marker_file"
    with open(test_filename, "w") as f:
        f.write("dummy")

    try:
        # If we pass the filename, it should be treated as a * ONLY IF IT IS IN LISTDIR.
        # But '2 * 2' expands to '2 <all files> 2'.
        # We need to pass a list that matches what os.listdir returns.
        # This is tricky because we don't know what other files are there.
        # BUT our logic says "if ANY arg is in listdir".
        # So passing our test file should trigger it.

        # '2', test_filename, '2' -> '2 * 2' -> 4
        assert run_calc(["2", test_filename, "2"]) == "4"
    finally:
        if os.path.exists(test_filename):
            os.remove(test_filename)


def test_floating_point_formatting():
    # Test suppression of floating point artifacts
    # 16.5 * 8.66 = 142.89 (normally 142.89000000000001)
    assert run_calc(["16.5", "*", "8.66"]) == "142.89"

    # Test that integer-like floats are printed as ints
    # 10.0 / 2 = 5.0 -> 5
    assert run_calc(["10", "/", "2"]) == "5"


def test_verbose_formatting_is_clean():
    # Verbose mode should now be clean (rounded)
    output = run_calc(["-v", "16.5", "*", "8.66"])
    # 16.5 * 8.66 = 142.89. Should not show 142.89000000000001
    assert "142.89" in output
    assert "142.89000000000001" not in output


def test_version_flag():
    # The output format is "PROG 0.1.0"
    output = run_calc(["--version"])
    # Our manual parser uses strict basename or fallback
    assert "0.1.0" in output


def test_help_flag():
    output = run_calc(["--help"])
    assert "usage: c.py" in output


def test_repl_mode():
    from unittest.mock import patch

    # Mock inputs: 2+2, exit
    with patch("builtins.input", side_effect=["2+2", "exit"]):
        output = run_calc(["repl"])
        assert "(c)alculator shell" in output
        assert "4" in output

    # Mock EOF
    with patch("builtins.input", side_effect=EOFError):
        output = run_calc(["shell"])
        assert "Goodbye!" in output

    # Mock multiple inputs
    with patch("builtins.input", side_effect=["10/2", "3*3", "exit"]):
        output = run_calc(["repl"])
        assert "5" in output
        assert "9" in output
