"""Reads generated code before it is allowed to run. This is the first wall; the sealed process is the second."""
from __future__ import annotations

import ast

PARTS = {"client.py": "API client", "auth.py": "Auth setup", "users_and_usage.py": "Users and usage", "errors.py": "Error handling", "pages.py": "Pagination", "history.py": "Logging"}
MODULES = {"cloudeagle_runtime", "__future__", "collections", "dataclasses", "datetime", "enum", "functools", "itertools", "json", "math", "operator", "re", "typing", "urllib.parse"} | {n[:-3] for n in PARTS}
NAMES = {"eval", "exec", "compile", "open", "__import__", "input", "globals", "locals", "vars", "breakpoint", "memoryview", "exit", "quit", "help", "setattr", "delattr"}
DUNDERS = {"__init__", "__iter__", "__next__", "__repr__", "__str__", "__enter__", "__exit__", "__len__", "__getitem__", "__contains__", "__eq__", "__hash__", "__post_init__", "__name__", "__call__"}


def inspect(files: dict[str, str]) -> list[str]:
    """Problems found, in plain words. An empty list means the code may go to the sandbox."""
    found = []
    for name in PARTS:
        if not files.get(name, "").strip():
            found.append(f"{name} ({PARTS[name]}) is missing.")
    for name, code in files.items():
        if name not in PARTS:
            found.append(f"{name} isn't one of the six parts.")
            continue
        if len(code) > 20_000:
            found.append(f"{name} is too long to review.")
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            found.append(f"{name}, line {e.lineno}: this isn't valid Python ({e.msg}).")
            continue
        for node in ast.walk(tree):
            at = f"{name}, line {getattr(node, 'lineno', '?')}"
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                if isinstance(node, ast.ImportFrom) and node.level:
                    mods = [(node.module or node.names[0].name)]
                    found.append(f"{at}: use plain imports between the parts, without a leading dot.")
                for m in mods:
                    if m not in MODULES:
                        found.append(f"{at}: importing {m!r} isn't allowed. An integration can only use CloudEagle's runtime and simple helpers.")
                if isinstance(node, ast.ImportFrom) and node.module == "cloudeagle_runtime":
                    for a in node.names:
                        if a.name.startswith("_") or a.name == "*":
                            found.append(f"{at}: reaching inside CloudEagle's runtime isn't allowed.")
            elif isinstance(node, ast.Name) and node.id in NAMES:
                found.append(f"{at}: {node.id} isn't allowed in an integration.")
            elif isinstance(node, ast.Attribute) and node.attr.startswith("_") and not (isinstance(node.value, ast.Name) and node.value.id in ("self", "cls")) and node.attr not in DUNDERS:
                found.append(f"{at}: reaching into {node.attr} isn't allowed.")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and "Bearer " in node.value and len(node.value) > 24:
                found.append(f"{at}: this looks like a token written into the code. Tokens come from the vault.")
    return found
