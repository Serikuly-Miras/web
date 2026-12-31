# Commit messages

A subject line, then a few short bullets with what changed:

```
Split the app into a package

- app/site renders and serves the pages
- app/api holds the endpoints
- nix deploy and service load app.main
```

- Start the subject with a capitalised verb: "Add", "Fix", "Move", not "Added"
  or "adding".
- Keep it under 72 characters, no full stop, no prefix like `feat:`.
- Say what changed: "Add fifo16 to the spade note", not "Update posts".
- Use 1 to 4 bullets, one line each. Skip them if the subject says it all.
- No long explanations and no trailers such as `Co-Authored-By`.
- One change per commit.

# FastAPI

Before changing API code, read the official skill that ships with the package:
`.venv/lib/python*/site-packages/fastapi/.agents/skills/fastapi/SKILL.md`
(run `uv sync` if it is missing).
