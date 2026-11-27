import asyncio
import hmac
import os
import struct
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import Response, StreamingResponse

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/api/hello")
def hello() -> dict[str, str]:
    return {"message": "hello"}


# --- remote display ---------------------------------------------------------
# PC pushes a 2560x1600 png, tablet streams "new frame" events and fetches it.
# Single uvicorn worker, so the latest frame simply lives in this process.

WIDTH, HEIGHT = 2560, 1600
MAX_BYTES = 32 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
KEEPALIVE_SECONDS = 15


def load_token() -> bytes:
    # prod: systemd LoadCredential; dev: DISPLAY_TOKEN env var
    creds = os.environ.get("CREDENTIALS_DIRECTORY")
    if creds:
        token = (Path(creds) / "display-token").read_text().strip()
    else:
        token = os.environ.get("DISPLAY_TOKEN", "").strip()
    if len(token) < 32:
        raise RuntimeError("display token missing or shorter than 32 chars")
    return token.encode()


TOKEN = load_token()


def require_token(request: Request) -> None:
    scheme, _, given = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not hmac.compare_digest(given.encode(), TOKEN):
        raise HTTPException(401, headers={"WWW-Authenticate": "Bearer"})


class Display:
    def __init__(self) -> None:
        self.frame: bytes | None = None
        self.version = 0
        self.changed = asyncio.Condition()

    async def publish(self, png: bytes) -> int:
        async with self.changed:
            self.frame = png
            self.version += 1
            self.changed.notify_all()
            return self.version


display = Display()


def check_png(data: bytes) -> None:
    # signature, then IHDR is always the first chunk: length, type, width, height
    if len(data) < 24 or data[:8] != PNG_SIGNATURE or data[12:16] != b"IHDR":
        raise HTTPException(415, "expected a png")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (WIDTH, HEIGHT):
        raise HTTPException(422, f"expected {WIDTH}x{HEIGHT}, got {width}x{height}")


@app.post("/api/display", dependencies=[Depends(require_token)])
async def push(request: Request) -> dict[str, int]:
    data = await request.body()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "png too large")
    check_png(data)
    return {"version": await display.publish(data)}


@app.get("/api/display/frame", dependencies=[Depends(require_token)])
def frame() -> Response:
    if display.frame is None:
        raise HTTPException(404, "nothing shown yet")
    return Response(
        display.frame,
        media_type="image/png",
        headers={"Cache-Control": "no-store", "X-Frame-Version": str(display.version)},
    )


@app.get("/api/display/events", dependencies=[Depends(require_token)])
async def events(request: Request) -> StreamingResponse:
    async def stream():
        seen = -1
        while not await request.is_disconnected():
            if display.version != seen:
                seen = display.version
                yield f"data: {seen}\n\n"
            try:
                async with display.changed:
                    await asyncio.wait_for(
                        display.changed.wait_for(lambda: display.version != seen),
                        KEEPALIVE_SECONDS,
                    )
            except TimeoutError:
                yield ": keepalive\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
