"""Container entrypoint for Sellbird.

Delegates all standard CLI commands to ``sellbird.cli.main``. When launching
``dashboard`` with ``SELLBIRD_ALLOWED_HOSTS`` set, serves the dashboard via the
official ``sellbird.dashboard.build_app(guard=...)`` hook so it can bind to
``0.0.0.0`` behind a reverse proxy (e.g. Traefik) while preserving Sellbird's
Host, Origin, Sec-Fetch-Site, Bearer-token, and security-header protections.

It also looks after the persistent home (``SELLBIRD_HOME``, a volume):

- copies in missing default files, and updates the ones nobody edited;
- loads the home's ``.env``, which Sellbird itself only looks for next to its code;
- restarts the engine if it was running when the container stopped, and leaves
  it off if someone pressed Stop;
- adds the commands ``set-key``, ``backup`` and ``restore``.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import shutil
import signal
import sqlite3
import sys
import tarfile
import tempfile
import time
from contextlib import closing
from pathlib import Path

CODE = Path(__file__).resolve().parent
DEFAULTS = ("sellbird.yaml", "prompts/*.md", "skills/*.md")
SHIPPED = ".shipped.json"            # hash of each default as last copied in
ENGINE_MARK = "engine-was-running"   # in data/: start the engine on next boot
ENGINE_STOP_SECONDS = 45             # below compose's stop_grace_period
# Runtime files that mean nothing in a backup.
NOT_BACKED_UP = {"sellbird.db", "sellbird.db-wal", "sellbird.db-shm", "sellbird.pid",
                 "sellbird.lock", "dashboard.json", ENGINE_MARK}


def _parse_allowed_hosts(raw: str) -> frozenset[str]:
    hosts: set[str] = set()
    for item in (raw or "").split(","):
        value = item.strip().lower()
        if not value:
            continue
        if value.startswith("[") and value.endswith("]"):
            value = value[1:-1]
        hosts.add(value)
    return frozenset(hosts)


def _public_base_url(allowed_hosts: frozenset[str]) -> str:
    explicit = os.environ.get("SELLBIRD_PUBLIC_URL", "").strip().rstrip("/")
    if explicit:
        return explicit
    first = sorted(allowed_hosts)[0]
    return f"https://{first}"


def _make_proxy_guard_cls():
    from sellbird import dashboard_auth as auth

    class ProxyAwareDashboardGuard:
        """Wraps Sellbird's DashboardGuard to accept explicitly configured
        reverse-proxy Host and matching Origin headers."""

        def __init__(
            self,
            app,
            *,
            store,
            agent_store=None,
            panes=None,
            allowed_hosts: frozenset[str] = frozenset(),
            port: int = 5555,
        ):
            self._inner = auth.DashboardGuard(
                app, store=store, agent_store=agent_store, panes=panes
            )
            self._allowed_hosts = frozenset(h.lower() for h in allowed_hosts if h)
            self._port = port

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self._inner(scope, receive, send)

            raw_headers = list(scope.get("headers") or [])
            headers: dict[str, list[str]] = {}
            for k, v in raw_headers:
                headers.setdefault(k.decode("latin-1").lower(), []).append(
                    v.decode("latin-1")
                )

            hosts = headers.get("host", [])
            host = auth.parse_host(hosts[0]) if len(hosts) == 1 else None
            if host is None or auth.is_loopback(host) or host not in self._allowed_hosts:
                return await self._inner(scope, receive, send)

            host_header = hosts[0].lower()
            loopback_host = f"127.0.0.1:{self._port}"
            path = scope.get("path", "")

            xfp = headers.get("x-forwarded-proto", [])
            proto = (
                xfp[0].split(",", 1)[0].strip().lower() if len(xfp) == 1 else "https"
            )
            if proto not in ("http", "https"):
                proto = "https"

            expected_origins = {f"{proto}://{host_header}"}
            if proto == "https" and host_header == f"{host}:443":
                expected_origins.add(f"https://{host}")
            elif proto == "http" and host_header == f"{host}:80":
                expected_origins.add(f"http://{host}")

            origins = headers.get("origin", [])
            rewrite_origin = (
                path != auth.CARD_NAV_PATH
                and len(origins) == 1
                and origins[0].lower() in expected_origins
            )

            new_headers = []
            for k, v in raw_headers:
                kl = k.lower()
                if kl == b"host":
                    new_headers.append((k, loopback_host.encode("latin-1")))
                elif kl == b"origin" and rewrite_origin:
                    new_headers.append((k, f"http://{loopback_host}".encode("latin-1")))
                else:
                    new_headers.append((k, v))

            new_scope = {**scope, "headers": new_headers}
            return await self._inner(new_scope, receive, send)

    return ProxyAwareDashboardGuard


def _home() -> Path:
    return Path(os.environ.get("SELLBIRD_HOME") or CODE).resolve()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_home(home: Path, code: Path = CODE) -> None:
    """Copy in missing defaults and refresh unedited ones. A file someone
    changed is never overwritten."""
    (home / "data").mkdir(parents=True, exist_ok=True)
    if home == code:
        return
    manifest = home / SHIPPED
    try:
        shipped = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        shipped = {}
    before = dict(shipped)
    for pattern in DEFAULTS:
        for src in sorted(code.glob(pattern)):
            rel, new = src.relative_to(code).as_posix(), _sha(src)
            dest = home / rel
            if dest.exists() or dest.is_symlink():
                current = _sha(dest) if dest.is_file() else ""
                if current != new and current != shipped.get(rel):
                    if shipped.get(rel) not in (None, new):
                        print(f"Kept your edited {rel}; this version ships a newer one "
                              f"({src}).", flush=True)
                        shipped[rel] = new
                    continue
            if not dest.exists() or _sha(dest) != new:
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".tmp")
                shutil.copyfile(src, tmp)
                os.replace(tmp, dest)
            shipped[rel] = new
    if shipped != before:
        manifest.write_text(json.dumps(shipped, indent=1, sort_keys=True), encoding="utf-8")


def _resume_engine(dash) -> None:
    """Start the engine if it was running when the container last stopped. A
    PID file left behind means it was cut off (a crash or a power cut); the
    dashboard's Stop button removes it."""
    mark = dash.PID_FILE.parent / ENGINE_MARK
    if not (mark.exists() or dash.PID_FILE.exists()):
        return
    result = asyncio.run(dash.start_sellbird())
    if result.get("success"):
        mark.unlink(missing_ok=True)
        print("Engine restarted: it was running when the container stopped.", flush=True)
    else:
        print(f"Engine not restarted: {result.get('message')}", flush=True)


def _pause_engine(dash) -> None:
    """Stop the engine with the container, and remember that it was running."""
    pid = dash._check_sellbird_pid()
    if not pid:
        return
    (dash.PID_FILE.parent / ENGINE_MARK).touch()
    child = dash._sellbird_process
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + ENGINE_STOP_SECONDS
    while time.monotonic() < deadline:
        # Reap our own child, or it stays a zombie that still looks alive.
        if child is not None and child.pid == pid:
            if child.poll() is not None:
                return
        elif not dash.pid_alive(pid):
            return
        time.sleep(0.2)
    print("The engine was still busy and is being cut off.", flush=True)


def _set_key() -> int:
    """Ask for the company's Anthropic API key and save it in the home's .env
    (owner-only). It is never shown, passed as an argument or logged."""
    import getpass

    if not sys.stdin.isatty():
        print("Run this with a terminal: docker exec -it ...", file=sys.stderr)
        return 2
    key = getpass.getpass("Anthropic API key (not shown): ").strip()
    if not key.startswith("sk-ant-") or any(c.isspace() for c in key):
        print("That doesn't look like an Anthropic API key. Nothing saved.", file=sys.stderr)
        return 1
    from sellbird.dashboard import _write_env_file

    _write_env_file({"ANTHROPIC_API_KEY": key})
    print("Saved. Restart the container to use it: docker restart sellbird")
    return 0


def _check_db(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db:
        result = db.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise RuntimeError(f"the database failed its integrity check: {result}")


def _backup(home: Path) -> int:
    """Write a .tar.gz of the home to stdout. The database is copied with
    SQLite's own backup, so it is consistent while Sellbird runs."""
    if sys.stdout.isatty():
        print("Send the output to a file: ... backup > sellbird.tar.gz", file=sys.stderr)
        return 2
    db_file = home / "data" / "sellbird.db"

    def keep(info):
        path = Path(info.name)
        drop = (path.parent == Path("data") and path.name in NOT_BACKED_UP
                or path.name.startswith("before-restore-") or path.name.endswith(".tmp"))
        return None if drop else info

    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "sellbird.db"
        if db_file.exists():
            with closing(sqlite3.connect(db_file, timeout=30)) as src, \
                    closing(sqlite3.connect(copy)) as dst:
                src.backup(dst)
            _check_db(copy)
        with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz") as tar:
            for item in sorted(home.iterdir()):
                tar.add(item, arcname=item.name, filter=keep)
            if copy.exists():
                tar.add(copy, arcname="data/sellbird.db")
    return 0


def _restore(home: Path) -> int:
    """Replace the home with a backup read from stdin. What was there is kept
    in data/before-restore-<time>/."""
    from sellbird.pidfile import loop_lock_held

    if loop_lock_held() or (home / "data" / "dashboard.json").exists():
        print("Sellbird is running (or was cut off). Stop the container first; if it is "
              "stopped, delete data/dashboard.json.", file=sys.stderr)
        return 1
    if sys.stdin.isatty():
        print("Give the backup on stdin: ... restore < sellbird.tar.gz", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(dir=home / "data", prefix="restore-", suffix=".tmp") as tmp:
        new = Path(tmp) / "new"
        with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as tar:
            tar.extractall(new, filter="data")
        if not (new / "data" / "sellbird.db").is_file():
            print("This isn't a Sellbird backup: it has no database. Nothing changed.",
                  file=sys.stderr)
            return 1
        _check_db(new / "data" / "sellbird.db")
        old = home / "data" / time.strftime("before-restore-%Y%m%d-%H%M%S")
        (old / "data").mkdir(parents=True, mode=0o700)
        for here, saved in ((home, old), (home / "data", old / "data")):
            for item in list(here.iterdir()):
                # data/ is its own volume, so its contents move, not the folder.
                if item == home / "data" or item == old or item == Path(tmp):
                    continue
                if item.name.startswith("before-restore-"):
                    continue
                shutil.move(item, saved / item.name)
        for source, here in ((new, home), (new / "data", home / "data")):
            for item in list(source.iterdir()):
                if item != new / "data":
                    shutil.move(item, here / item.name)
    print(f"Restored. The previous files are in {old}.")
    return 0


def _run_proxy_dashboard(argv: list[str], allowed_hosts: frozenset[str]) -> int:
    parser = argparse.ArgumentParser(prog="sellbird dashboard")
    parser.add_argument(
        "--host",
        default=os.environ.get("SELLBIRD_DASHBOARD_HOST", "0.0.0.0"),
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("SELLBIRD_DASHBOARD_PORT", "5555")),
    )
    parser.add_argument("--url", action="store_true")
    args = parser.parse_args(argv)

    if not 1 <= args.port <= 65535:
        print(f"  Invalid port: {args.port}. Must be 1-65535.", file=sys.stderr)
        return 2

    import uvicorn
    from starlette.middleware import Middleware

    from sellbird import dashboard as dash
    from sellbird import dashboard_auth as auth
    from sellbird import dashboard_instance

    try:
        token = dash.token_store.get()
    except auth.TokenError as exc:
        print(f"  {exc}", file=sys.stderr)
        return 1

    public_url = f"{_public_base_url(allowed_hosts)}/#token={token}"
    if args.url:
        print(public_url)
        return 0

    guard_cls = _make_proxy_guard_cls()
    proxied_app = dash.build_app(
        guard=Middleware(
            guard_cls,
            store=dash.token_store,
            agent_store=dash.agent_token_store,
            panes=dash.pane_sessions,
            allowed_hosts=allowed_hosts,
            port=args.port,
        )
    )

    # The unlock link holds the token, so it never goes to the container log.
    print(f"Sellbird dashboard running at {_public_base_url(allowed_hosts)}. For the unlock "
          "link: docker exec sellbird python /app/entrypoint.py dashboard --url", flush=True)

    dashboard_instance.write(
        dash.DB_PATH.parent,
        host="127.0.0.1",
        port=args.port,
        instance=dash.INSTANCE_ID,
    )
    # uvicorn raises the signal again once it has shut down; without a handler
    # of our own that would end the process before the engine is stopped.
    signal.signal(signal.SIGTERM, lambda *_: None)
    _resume_engine(dash)
    try:
        uvicorn.run(
            proxied_app,
            host=args.host,
            port=args.port,
            log_level="warning",
            proxy_headers=False,
            server_header=False,
            date_header=False,
            timeout_graceful_shutdown=5,
        )
    finally:
        _pause_engine(dash)
        dashboard_instance.remove(dash.DB_PATH.parent, instance=dash.INSTANCE_ID)
    return 0


def main() -> None:
    allowed_hosts = _parse_allowed_hosts(os.environ.get("SELLBIRD_ALLOWED_HOSTS", ""))
    args = sys.argv[1:]
    home = _home()
    if args[:1] == ["backup"]:
        sys.exit(_backup(home))
    if args[:1] == ["restore"]:
        sys.exit(_restore(home))
    prepare_home(home)
    if args[:1] == ["set-key"]:
        sys.exit(_set_key())
    from dotenv import load_dotenv

    load_dotenv(home / ".env")
    if (
        allowed_hosts
        and args
        and args[0] == "dashboard"
        and "-h" not in args[1:]
        and "--help" not in args[1:]
    ):
        sys.exit(_run_proxy_dashboard(args[1:], allowed_hosts))

    from sellbird.cli import main as sellbird_main

    sellbird_main()


if __name__ == "__main__":
    main()
