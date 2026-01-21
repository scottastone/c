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


def main(args_list=None):
    if args_list is None:
        args = sys.argv[1:]
    else:
        args = args_list

    verbose = False
    expression_parts = []

    for arg in args:
        if arg in ("--help", "-h"):
            print("usage: c.py [-h] [--version] [-v] expression")
            print("\nc calculator")
            print("\npositional arguments:")
            print("  expression  Math expression to evaluate")
            print("\noptions:")
            print("  -h, --help  show this help message and exit")
            print("  --version   show program's version number and exit")
            print("  -v, --verbose Show evaluation steps")
            return
        elif arg == "--version":
            prog = sys.argv[0] if sys.argv else "c.py"
            import os

            print(f"{os.path.basename(prog)} 0.1.0")
            return
        elif arg in ("-v", "--verbose"):
            verbose = True
        else:
            expression_parts.append(arg)

    expression_parts = reconstruct_globs(expression_parts)

    if not expression_parts:
        print("Usage: c <expression>")
        return

    raw_expression = " ".join(expression_parts)
    expression = raw_expression.replace(" ", "").replace("^", "**")

    import re

    expression = re.sub(r"(\d)i\b", r"\1j", expression)
    expression = re.sub(r"(?<![a-zA-Z])i\b", "1j", expression)

    try:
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
                    left = self.visit(node.left)
                    right = self.visit(node.right)
                    op_type = type(node.op)
                    if op_type in self.ops:
                        res = self.ops[op_type](left, right)
                        l_str = format_result(left)
                        r_str = format_result(right)
                        res_str = format_result(res)
                        print(
                            f"{l_str} {self.op_syms.get(op_type, '?')} {r_str} = {res_str}"
                        )
                        return res
                    raise ValueError(f"Unknown operator: {op_type}")

                def visit_UnaryOp(self, node):
                    op = self.visit(node.operand)
                    op_type = type(node.op)
                    if op_type in self.ops:
                        res = self.ops[op_type](op)
                        op_str = format_result(op)
                        res_str = format_result(res)
                        print(f"{self.op_syms.get(op_type, '?')}{op_str} = {res_str}")
                        return res
                    raise ValueError(f"Unknown unary operator: {op_type}")

                def visit_Call(self, node):
                    if isinstance(node.func, ast.Name):
                        name = node.func.id
                    else:
                        return self.generic_visit(node)

                    args = [self.visit(arg) for arg in node.args]
                    if hasattr(math, name):
                        res = getattr(math, name)(*args)
                        args_str = ", ".join(format_result(a) for a in args)
                        print(f"{name}({args_str}) = {format_result(res)}")
                        return res
                    raise ValueError(f"Unknown function: {name}")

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

    except Exception as e:
        print(f"Error: {e}")
        hint = check_for_glob_error(" ".join(expression_parts))
        if hint:
            print(hint)
        sys.exit(1)


if __name__ == "__main__":
    main()
