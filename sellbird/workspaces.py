"""Multiple self-hosted workspaces in one Sellbird install.

Each workspace is a complete home folder: its own ``sellbird.yaml``, ``.env``,
prompts, skills, tokens and ``data/sellbird.db``. The existing home folder
remains the default workspace, so an upgrade changes nothing. Extra
workspaces live under ``<home>/workspaces/<id>/``.

A small registry in ``<home>/data/workspaces.json`` keeps each workspace's
display name and which one is active. A workspace id is a filesystem-safe slug
and never changes when its display name is changed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sellbird.paths import PROJECT_ROOT
from sellbird.workspace_home import Home

_INITIAL_PROJECT_ROOT = PROJECT_ROOT

WORKSPACES_DIRNAME = "workspaces"
REGISTRY_REL = Path("data") / "workspaces.json"
DEFAULT_ID = "default"
DEFAULT_NAME = "Default"
ENV_WORKSPACE = "SELLBIRD_WORKSPACE"
MAX_NAME_LENGTH = 80
MAX_ID_LENGTH = 48


class WorkspaceError(ValueError):
    """A workspace can't be created, found or changed."""


class WorkspaceNotFound(WorkspaceError):
    """No workspace matches the id or name."""


@dataclass(frozen=True)
class Workspace:
    id: str
    name: str
    root: Path
    created_at: str = ""

    @property
    def is_default(self) -> bool:
        return self.id == DEFAULT_ID

    @property
    def home(self) -> Home:
        return Home.for_root(self.root)

    def view(self, *, active: str = "", current: str = "") -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "default": self.is_default,
            "active": self.id == active,
            "current": self.id == current,
        }


def _base(explicit: Path | str | None = None) -> Path:
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    from sellbird.workspace_home import _HOME

    active = _HOME.get()
    if active is not None:
        root = Path(active.root)
        if root.parent.name == WORKSPACES_DIRNAME:
            return root.parent.parent
        return root
    if Path(PROJECT_ROOT) != Path(_INITIAL_PROJECT_ROOT):
        return Path(PROJECT_ROOT).expanduser().resolve()
    dash = sys.modules.get("sellbird.dashboard")
    dash_root = getattr(dash, "PROJECT_ROOT", None) if dash is not None else None
    if dash_root is not None and Path(dash_root) != Path(_INITIAL_PROJECT_ROOT):
        return Path(dash_root).expanduser().resolve()
    from sellbird import paths
    if Path(paths.PROJECT_ROOT) != Path(_INITIAL_PROJECT_ROOT):
        return Path(paths.PROJECT_ROOT).expanduser().resolve()
    return Path(PROJECT_ROOT).expanduser().resolve()


def base_root(explicit: Path | str | None = None) -> Path:
    """The home folder that owns the workspace registry and workspace folders."""
    return _base(explicit)


def _registry_path(base: Path) -> Path:
    return base / REGISTRY_REL


def _default_entry() -> dict:
    return {"id": DEFAULT_ID, "name": DEFAULT_NAME, "created_at": ""}


def _clean_registry(raw) -> dict:
    workspaces: list[dict] = []
    seen_ids: set[str] = set()
    if isinstance(raw, dict) and isinstance(raw.get("workspaces"), list):
        for item in raw["workspaces"]:
            if not isinstance(item, dict):
                continue
            wid = str(item.get("id") or "").strip()
            name = str(item.get("name") or "").strip()
            if not wid or wid in seen_ids:
                continue
            if wid != DEFAULT_ID and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", wid):
                continue
            workspaces.append({
                "id": wid,
                "name": name or (DEFAULT_NAME if wid == DEFAULT_ID else wid.replace("-", " ").title()),
                "created_at": str(item.get("created_at") or ""),
            })
            seen_ids.add(wid)
    if DEFAULT_ID not in seen_ids:
        workspaces.insert(0, _default_entry())
    active = str(raw.get("active") or "").strip() if isinstance(raw, dict) else ""
    if active not in seen_ids:
        active = DEFAULT_ID
    return {"active": active, "workspaces": workspaces}


def _read_registry(base: Path | str | None = None) -> dict:
    base = _base(base)
    path = _registry_path(base)
    if not path.exists():
        return _clean_registry({})
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise WorkspaceError(f"Couldn't read the workspace list at {path}: {e}") from e
    return _clean_registry(raw)


def _write_registry(data: dict, base: Path | str | None = None) -> None:
    base = _base(base)
    path = _registry_path(base)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(_clean_registry(data), indent=2, sort_keys=False) + "\n"
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(payload, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _workspace_root(wid: str, base: Path) -> Path:
    if wid == DEFAULT_ID:
        return base
    return base / WORKSPACES_DIRNAME / wid


def _from_entry(entry: dict, base: Path) -> Workspace:
    wid = entry["id"]
    return Workspace(
        id=wid,
        name=entry["name"],
        root=_workspace_root(wid, base),
        created_at=entry.get("created_at") or "",
    )


def slugify(name: str) -> str:
    """A filesystem-safe workspace id derived from a display name."""
    text = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:MAX_ID_LENGTH].strip("-") or "workspace"


def _clean_name(name: str) -> str:
    value = " ".join(str(name or "").split())
    if not value:
        raise WorkspaceError("Give the workspace a name.")
    if len(value) > MAX_NAME_LENGTH:
        raise WorkspaceError(f"A workspace name can be up to {MAX_NAME_LENGTH} characters.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise WorkspaceError("A workspace name can't contain control characters.")
    return value


def list_workspaces(base: Path | str | None = None) -> list[Workspace]:
    """Every workspace, the default first."""
    base = _base(base)
    data = _read_registry(base)
    return [_from_entry(entry, base) for entry in data["workspaces"]]


def find_workspace(ref: str, base: Path | str | None = None) -> Workspace | None:
    """The workspace named by id or display name (case-insensitive), or None."""
    key = str(ref or "").strip()
    if not key:
        return None
    base = _base(base)
    workspaces = list_workspaces(base)
    for workspace in workspaces:
        if workspace.id == key:
            return workspace
    folded = key.casefold()
    for workspace in workspaces:
        if workspace.name.casefold() == folded:
            return workspace
    return None


def get_workspace(ref: str, base: Path | str | None = None) -> Workspace:
    workspace = find_workspace(ref, base)
    if workspace is None:
        raise WorkspaceNotFound(f"No workspace named {ref!r}. "
                                "Run `sellbird workspace list` to see them.")
    return workspace


def active_workspace(base: Path | str | None = None) -> Workspace:
    """The workspace selected as active; the default when none is recorded."""
    base = _base(base)
    data = _read_registry(base)
    active_id = data["active"]
    for workspace in (_from_entry(entry, base) for entry in data["workspaces"]):
        if workspace.id == active_id:
            return workspace
    return _from_entry(_default_entry(), base)


def current_workspace(base: Path | str | None = None) -> Workspace:
    """The workspace a command should use: SELLBIRD_WORKSPACE, else the active one."""
    override = (os.environ.get(ENV_WORKSPACE) or "").strip()
    if override:
        return get_workspace(override, base)
    return active_workspace(base)


def resolve_workspace(ref: str | None = None, base: Path | str | None = None) -> Workspace:
    """Resolve an explicit workspace reference, or the active one when omitted."""
    if ref is not None and str(ref).strip():
        return get_workspace(str(ref), base)
    return active_workspace(base)


def set_active_workspace(ref: str, base: Path | str | None = None) -> Workspace:
    base = _base(base)
    workspace = get_workspace(ref, base)
    data = _read_registry(base)
    data["active"] = workspace.id
    _write_registry(data, base)
    return workspace


def switch_workspace(ref: str, base: Path | str | None = None) -> Workspace:
    """Alias for set_active_workspace."""
    return set_active_workspace(ref, base)


def _seed_workspace(root: Path) -> None:
    from sellbird import home as home_mod
    source = home_mod.bundled_defaults()
    try:
        created = home_mod.seed_home(root, source)
    except Exception:
        created = []
    if not created and not (root / "sellbird.yaml").exists() and source is not None:
        # A test or embedder may stub seed_home out; a new workspace still
        # starts from the shipped template, prompts and skills when available.
        source = Path(source)
        if source.resolve() != root.resolve():
            for pattern in home_mod.SEED_GLOBS:
                for src in sorted(source.glob(pattern)):
                    if not src.is_file():
                        continue
                    dest = root / src.relative_to(source)
                    if dest.exists() or dest.is_symlink():
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dest)


def create_workspace(name: str, base: Path | str | None = None, *,
                     activate: bool = False) -> Workspace:
    """Create a new, empty workspace home seeded with Sellbird's defaults."""
    base = _base(base)
    clean = _clean_name(name)
    data = _read_registry(base)
    folded = clean.casefold()
    for entry in data["workspaces"]:
        if entry["name"].casefold() == folded:
            raise WorkspaceError(f"A workspace named {clean!r} already exists.")
    base_slug = slugify(clean)
    if base_slug == DEFAULT_ID:
        base_slug = "workspace"
    existing_ids = {entry["id"] for entry in data["workspaces"]}
    wid = base_slug
    counter = 2
    while wid in existing_ids or (base / WORKSPACES_DIRNAME / wid).exists():
        suffix = f"-{counter}"
        wid = base_slug[:MAX_ID_LENGTH - len(suffix)].rstrip("-") + suffix
        counter += 1
    root = base / WORKSPACES_DIRNAME / wid
    root.mkdir(parents=True, exist_ok=True)
    (root / "data").mkdir(parents=True, exist_ok=True)
    _seed_workspace(root)
    entry = {
        "id": wid,
        "name": clean,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    data["workspaces"].append(entry)
    if activate:
        data["active"] = wid
    _write_registry(data, base)
    return _from_entry(entry, base)


def rename_workspace(ref: str, new_name: str, base: Path | str | None = None) -> Workspace:
    base = _base(base)
    workspace = get_workspace(ref, base)
    clean = _clean_name(new_name)
    data = _read_registry(base)
    folded = clean.casefold()
    for entry in data["workspaces"]:
        if entry["id"] != workspace.id and entry["name"].casefold() == folded:
            raise WorkspaceError(f"A workspace named {clean!r} already exists.")
    for entry in data["workspaces"]:
        if entry["id"] == workspace.id:
            entry["name"] = clean
            _write_registry(data, base)
            return _from_entry(entry, base)
    raise WorkspaceNotFound(f"No workspace named {ref!r}.")


def delete_workspace(ref: str, base: Path | str | None = None) -> Workspace:
    """Delete a workspace and its folder. The default workspace can't be deleted."""
    base = _base(base)
    workspace = get_workspace(ref, base)
    if workspace.id == DEFAULT_ID:
        raise WorkspaceError("The default workspace can't be deleted.")
    data = _read_registry(base)
    workspaces_dir = (base / WORKSPACES_DIRNAME).resolve()
    root = workspace.root.resolve()
    if root.parent != workspaces_dir or root == workspaces_dir:
        raise WorkspaceError("Refusing to delete a folder outside the workspaces directory.")
    if workspace.root.is_symlink():
        raise WorkspaceError("Refusing to delete a workspace that is a symbolic link.")
    data["workspaces"] = [entry for entry in data["workspaces"] if entry["id"] != workspace.id]
    if data["active"] == workspace.id:
        data["active"] = DEFAULT_ID
    _write_registry(data, base)
    if workspace.root.exists():
        shutil.rmtree(workspace.root)
    return workspace


def workspace_for_home(home: Home, base: Path | str | None = None) -> Workspace | None:
    """The workspace a Home belongs to, or None for an unrelated home."""
    base = _base(base)
    if getattr(home, "config_file", None) is None and Path(home.root).resolve() == base:
        return _from_entry(_default_entry(), base)
    root = Path(home.root).resolve()
    for workspace in list_workspaces(base):
        if workspace.root.resolve() == root:
            return workspace
    return None


def workspace_id_for_home(home: Home, base: Path | str | None = None) -> str:
    workspace = workspace_for_home(home, base)
    return workspace.id if workspace is not None else ""


def workspace_home(ref: str | None = None, base: Path | str | None = None) -> Home:
    """The Home folder for a workspace (the active one when ref is omitted)."""
    return resolve_workspace(ref, base).home
