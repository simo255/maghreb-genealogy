"""Offline audit. Reads source as data only. Run from project root."""

import ast
import collections
import pathlib

for d in sorted(pathlib.Path(".audit").iterdir()):
    if not d.is_dir():
        continue
    files = [p for p in d.rglob("*") if p.is_file() and ".git" not in p.parts]
    sizes = collections.Counter()
    dependencies = collections.Counter()
    declarations = 0
    for p in files:
        if p.suffix not in {
            ".py",
            ".md",
            ".js",
            ".ts",
            ".tsx",
            ".mjs",
            ".rb",
            ".sh",
            ".html",
            ".json",
            ".yaml",
            ".toml",
            ".txt",
        }:
            continue
        data = p.read_text(encoding="utf-8-sig", errors="replace")
        sizes[p.suffix] += len(data)
        if p.suffix == ".py":
            try:
                nodes = ast.walk(ast.parse(data))
                for n in nodes:
                    if isinstance(
                        n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                    ):
                        declarations += 1
                    if isinstance(n, ast.ImportFrom) and n.module:
                        dependencies[n.module.split(".")[0]] += 1
                    if isinstance(n, ast.Import):
                        dependencies.update(x.name.split(".")[0] for x in n.names)
            except SyntaxError:
                print("Skipped AST", p)
    print(d.name, len(files), "files", declarations, "Python definitions", sizes)
    print("Imports", dependencies.most_common(20))
    for p in [
        d / "AGENTS.md",
        d / "CLAUDE.md",
        d / "SKILL.md",
        d / "README.md",
        d / "skills/gra/SKILL.md",
        d / ".claude/skills/family-history/SKILL.md",
    ]:
        if p.exists():
            print(p.relative_to(d), len(p.read_text(encoding="utf8")), "characters")
