import sys


def format_result(value):
    if isinstance(value, complex):
        real = value.real
        imag = value.imag
        if imag == 0:
            return format_result(real)

        real_str = format_result(real)
        imag_str = format_result(imag)

        if real == 0:
            return f"{imag_str}i"

        sign = "+" if imag >= 0 else ""
        return f"{real_str}{sign}{imag_str}i"

    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return str(round(value, 10))

    return str(value)


def reconstruct_globs(args):
    import os

    if not args:
        return args

    try:
        current_files = set(os.listdir("."))
    except OSError:
        return args

    new_args = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in current_files:
            j = i + 1
            while j < len(args) and args[j] in current_files:
                j += 1
            new_args.append("*")
            i = j
        else:
            new_args.append(arg)
            i += 1
    return new_args


def check_for_glob_error(expression):
    import os

    parts = expression.split()
    if not parts:
        return None

    found_files = []
    try:
        current_files = set(os.listdir("."))
    except OSError:
        return None

    for part in parts:
        if part in current_files:
            found_files.append(part)

    if found_files:
        files_str = ", ".join(found_files[:3])
        return f"\nHint: It looks like '*' (wildcard) was expanded by your shell because found files: {files_str}...\nTry quoting the expression: '2 * 2'"
    return None


def evaluate_expression(expression, verbose=False):
    from rich import print
    import re

    expression = re.sub(r"(\d)i\b", r"\1j", expression)
    expression = re.sub(r"(?<![a-zA-Z])i\b", "1j", expression)

    if verbose:
        import ast
        import operator
        import math

        class VerboseEvaluator(ast.NodeVisitor):
            def __init__(self):
                self.ops = {
                    ast.Add: operator.add,
                    ast.Sub: operator.sub,
                    ast.Mult: operator.mul,
                    ast.Div: operator.truediv,
                    ast.Pow: operator.pow,
                    ast.USub: operator.neg,
                    ast.UAdd: operator.pos,
                    ast.BitXor: operator.xor,
                    ast.BitOr: operator.or_,
                    ast.BitAnd: operator.and_,
                    ast.FloorDiv: operator.floordiv,
                    ast.Mod: operator.mod,
                }
                self.op_syms = {
                    ast.Add: "+",
                    ast.Sub: "-",
                    ast.Mult: "*",
                    ast.Div: "/",
                    ast.Pow: "**",
                    ast.USub: "-",
                    ast.UAdd: "+",
                    ast.BitXor: "^",
                    ast.BitOr: "|",
                    ast.BitAnd: "&",
                    ast.FloorDiv: "//",
                    ast.Mod: "%",
                }

            def visit_BinOp(self, node):
                left_val = self.visit(node.left)
                right_val = self.visit(node.right)
                op_type = type(node.op)
                if op_type in self.ops:
                    res = self.ops[op_type](left_val, right_val)
                    l_str = format_result(left_val)
                    r_str = format_result(right_val)
                    res_str = format_result(res)
                    print(
                        f"{l_str} {self.op_syms.get(op_type, '?')} {r_str} = {res_str}"
                    )
                    return res
                raise ValueError(f"Unknown operator: {op_type}")

            def visit_UnaryOp(self, node):
                operand = self.visit(node.operand)
                op_type = type(node.op)
                if op_type in self.ops:
                    res = self.ops[op_type](operand)
                    op_str = format_result(operand)
                    res_str = format_result(res)
                    print(f"{self.op_syms.get(op_type, '?')}{op_str} = {res_str}")
                    return res
                raise ValueError(f"Unknown unary operator: {op_type}")

            def visit_Call(self, node):
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                else:
                    return self.generic_visit(node)

                args = [self.visit(arg) for arg in node.args]
                if hasattr(math, func_name):
                    res = getattr(math, func_name)(*args)
                    args_str = ", ".join(format_result(a) for a in args)
                    print(f"{func_name}({args_str}) = {format_result(res)}")
                    return res
                raise ValueError(f"Unknown function: {func_name}")

            def visit_Constant(self, node):
                return node.value

            def evaluate(self, expr):
                return self.visit(ast.parse(expr, mode="eval").body)

        VerboseEvaluator().evaluate(expression)
    else:
        import math

        eval_ns = {}
        eval_ns.update(math.__dict__)
        print(format_result(eval(expression, eval_ns)))


def repl(verbose=False):
    from rich import print
    import readline
    import atexit
    import os

    histfile = os.path.expanduser("~/.c_history")
    try:
        readline.read_history_file(histfile)
        readline.set_history_length(1000)
    except (FileNotFoundError, OSError):
        pass

    atexit.register(readline.write_history_file, histfile)
    print(
        "[bold red]c[/bold red]alculator shell. Type [bold]'exit'[/bold] to quit, or [bold]'verbose'[/bold] for verbose output."
    )
    while True:
        try:
            line = input(">>> ")
            if not line.strip():
                continue
            if line.strip().lower() in ("exit", "quit"):
                print("goodbye!")
                break
            if line.strip().lower() == "verbose":
                verbose = not verbose
                print(f"Verbose mode is now {'on' if verbose else 'off'}")
                continue
            if line.strip().lower() == "help":
                print("This is the [bold red]c[/bold red]alculator shell.")
                print(
                    "Enter a math equation like [bold]'2 + 2'[/bold] to see the output."
                )
                print("Type [bold]'exit'[/bold] or [bold]'quit'[/bold] to quit.")
                print("Type [bold]'verbose'[/bold] to toggle verbose mode.")
                continue

            expr = line.replace("^", "**")
            evaluate_expression(expr, verbose)

        except (EOFError, KeyboardInterrupt):
            print("\ngoodbye!")
            break
        except Exception as e:
            print(f"error: {e}")


def main(args_list=None):
    import argparse

    parser = argparse.ArgumentParser(description="c calculator", prog="c.py")
    parser.add_argument(
        "expression",
        nargs="*",
        help="Math expression to evaluate or 'shell' used for REPL",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Show evaluation steps"
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")

    args = parser.parse_args(args_list)

    if not args.expression:
        parser.print_help()
        return

    if len(args.expression) == 1 and args.expression[0].lower() in ("shell", "repl"):
        repl(args.verbose)
        return

    expression_parts = reconstruct_globs(args.expression)
    raw_expression = " ".join(expression_parts)
    expression = raw_expression.replace(" ", "").replace("^", "**")

    try:
        evaluate_expression(expression, args.verbose)
    except Exception as e:
        print(f"Error: {e}")
        hint = check_for_glob_error(" ".join(expression_parts))
        if hint:
            print(hint)
        sys.exit(1)


if __name__ == "__main__":
    main()
