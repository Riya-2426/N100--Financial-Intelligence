import ast
from pathlib import Path


SRC_DIR = Path("src")


def make_docstring(function_name):
    """Create a simple one-line docstring from a function name."""
    name = function_name.replace("_", " ").strip()
    return f"{name.capitalize()}."


def process_file(path):
    """Add missing one-line docstrings to public functions in one Python file."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    lines = source.splitlines(keepends=True)
    insertions = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        if node.name.startswith("_"):
            continue

        if ast.get_docstring(node):
            continue

        if not node.body:
            continue

        first_statement = node.body[0]

        if isinstance(first_statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        indentation = " " * (first_statement.col_offset)

        docstring = (
            f'{indentation}"""{make_docstring(node.name)}"""\n'
        )

        insertions.append(
            (first_statement.lineno - 1, docstring)
        )

    # Insert from bottom to top so line numbers remain valid.
    for line_number, docstring in sorted(
        insertions,
        reverse=True,
    ):
        lines.insert(line_number, docstring)

    if insertions:
        path.write_text(
            "".join(lines),
            encoding="utf-8",
        )

    return len(insertions)


def main():
    """Add missing public-function docstrings throughout src."""
    total = 0

    for path in SRC_DIR.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue

        count = process_file(path)

        if count:
            print(f"{path}: added {count} docstrings")

        total += count

    print()
    print(f"Total docstrings added: {total}")


if __name__ == "__main__":
    main()