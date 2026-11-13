import asyncio
from contextlib import AsyncExitStack, asynccontextmanager, suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict

from ..config import load_run
from ..simulation.baseline import Baseline
from ..simulation.world import Scenario
from .session import Live, Replay, packet


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: str
    value: int | None = None


async def clock(session):
    while True:
        await asyncio.sleep(0.6 / session.speed)
        if not session.paused and not session.frame["finished"]:
            session.update(advance=True)


def make_app(
    config: Path,
    record: Path | None = None,
    replay: Path | None = None,
    memory_db: Path | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            if replay is None:
                run = load_run(config)
                if run.mode != "sync" or run.roles["small"] or run.roles["large"]:
                    raise ValueError(
                        "La passerelle M04 utilise une baseline synchrone à règles"
                    )
                sim = Baseline(
                    Scenario(run, Path("configs/scenarios/corvale_map.yaml"))
                )
                if record:
                    record.parent.mkdir(parents=True, exist_ok=True)
                stream = (
                    stack.enter_context(record.open("x", encoding="utf-8"))
                    if record
                    else None
                )
                database = memory_db
                if database is None:
                    temp = stack.enter_context(TemporaryDirectory(dir=Path.cwd()))
                    database = Path(temp) / "memory.sqlite3"
                app.state.session = Live(sim, stream, database)
                stack.callback(app.state.session.repo.close)
            else:
                app.state.session = Replay(replay)
            task = asyncio.create_task(clock(app.state.session))
            try:
                yield
            finally:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    app = FastAPI(title="FIÈVRE GRISE · Corvale", lifespan=lifespan)

    @app.get("/health")
    async def health():
        state = app.state.session.frame
        return {
            key: state[key] for key in ("session", "mode", "revision", "tick", "paused")
        }

    @app.post("/commands")
    async def command(request: Command):
        try:
            app.state.session.command(request.action, request.value)
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        return {"accepted": request.action}

    @app.websocket("/stream")
    async def stream(websocket: WebSocket):
        await websocket.accept()
        previous = None
        try:
            while True:
                current = app.state.session.frame
                if previous is None or current["revision"] != previous["revision"]:
                    await websocket.send_json(packet(current, previous))
                    previous = current
                try:
                    message = await asyncio.wait_for(websocket.receive(), timeout=0.05)
                except TimeoutError:
                    continue
                if message["type"] == "websocket.disconnect":
                    break
                await websocket.close(code=1008)
                break
        except WebSocketDisconnect:
            pass

    return app
