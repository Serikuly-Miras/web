# Commit messages

One line, no body, no trailers such as `Co-Authored-By`:

```
Split the app into a package
```

- Start with a capitalised verb: "Add", "Fix", "Move", not "Added" or "adding".
- Keep it under 72 characters, no full stop, no prefix like `feat:`.
- Say what changed: "Add fifo16 to the spade note", not "Update posts".
- One change per commit.

# FastAPI

Before changing API code, read the official skill that ships with the package:
`.venv/lib/python*/site-packages/fastapi/.agents/skills/fastapi/SKILL.md`
(run `uv sync` if it is missing).
