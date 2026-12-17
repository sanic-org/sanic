import ast

from importlib import import_module
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "item",
    (
        "__version__",
        "Sanic",
        "Blueprint",
        "HTTPMethod",
        "HTTPResponse",
        "Request",
        "Websocket",
        "empty",
        "file",
        "html",
        "json",
        "redirect",
        "text",
    ),
)
def test_imports(item):
    import_module("sanic", item)


def _jumps_out_of_finally(node, in_loop=False):
    # Yields return, break and continue statements that leave a finally
    # block (PEP 765), skipping nested functions, classes and loops.
    for child in ast.iter_child_nodes(node):
        skip = (
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.Lambda,
            ast.ClassDef,
        )
        if isinstance(child, skip):
            continue
        if isinstance(child, ast.Return) or (
            isinstance(child, (ast.Break, ast.Continue)) and not in_loop
        ):
            yield child
        yield from _jumps_out_of_finally(
            child,
            in_loop or isinstance(child, (ast.For, ast.AsyncFor, ast.While)),
        )


def test_no_return_break_or_continue_in_finally():
    # Python 3.14 warns about these on import (SyntaxWarning, PEP 765), and
    # they silently swallow any exception raised in the try block.
    import sanic

    found = []
    for path in sorted(Path(sanic.__file__).parent.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            for block in getattr(node, "finalbody", []):
                wrapper = ast.Module(body=[block], type_ignores=[])
                for jump in _jumps_out_of_finally(wrapper):
                    found.append(f"{path.name}:{jump.lineno}")
    assert found == []
