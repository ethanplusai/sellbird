"""Workspaces: one folder per project, applied onto Sellbird's own config.

A workspace (``workspaces/<name>/workspace.yaml``) holds the parts of the
configuration that differ per project: who to look for (``icp``), what is sold
(``product``), who is writing (``persona``) and how (``writer``). Applying one
merges those sections into ``sellbird.local.yaml``, the file Sellbird reads
first. Nothing else is touched: ``channels`` (sending) and ``compliance`` are
deliberately not applicable from a workspace file, so choosing a project can
never switch on autopilot or change who may be contacted.

One Sellbird home holds one project's data. To run two projects side by side,
give each its own home (its own container and volume).
"""

import os
import re
from pathlib import Path

import yaml

from sellbird.config import ConfigError, SellbirdConfig, _find_config_file

APPLICABLE = ("icp", "product", "persona", "writer")
WORKSPACES_ENV = "SELLBIRD_WORKSPACES"
_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")


def workspaces_dir() -> Path:
    from sellbird.config import PROJECT_ROOT
    override = os.environ.get(WORKSPACES_ENV, "").strip()
    return Path(override) if override else Path(PROJECT_ROOT) / "workspaces"


def list_workspaces() -> list[str]:
    root = workspaces_dir()
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir()
                  if _NAME.match(p.name) and (p / "workspace.yaml").is_file())


def _merge(base, extra):
    """Dicts merge key by key; anything else (lists included) is replaced."""
    if isinstance(base, dict) and isinstance(extra, dict):
        out = dict(base)
        for key, value in extra.items():
            out[key] = _merge(base.get(key), value) if key in base else value
        return out
    return extra


def apply_workspace(name: str) -> Path:
    """Merge the workspace into sellbird.local.yaml; return the file written."""
    if not _NAME.match(name or ""):
        raise ConfigError(f"Invalid workspace name: {name!r}")
    source = workspaces_dir() / name / "workspace.yaml"
    if not source.is_file():
        known = ", ".join(list_workspaces()) or "none found"
        raise ConfigError(f"No workspace {name!r} in {workspaces_dir()} (found: {known}).")
    try:
        section = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML in {source.name}: {e}")
    if not isinstance(section, dict):
        raise ConfigError(f"{source.name} must be a mapping.")
    extra = sorted(set(section) - set(APPLICABLE))
    if extra:
        raise ConfigError(
            f"{source.name} sets {', '.join(extra)}; a workspace may only set "
            f"{', '.join(APPLICABLE)}.")

    current = Path(_find_config_file())
    base = yaml.safe_load(current.read_text(encoding="utf-8-sig")) or {}
    merged = _merge(base, section)
    try:
        SellbirdConfig(**merged)
    except Exception as e:  # pydantic's message names the field
        raise ConfigError(f"The merged configuration is not valid: {e}")

    target = current.with_name("sellbird.local.yaml")
    if target.exists():
        backup = target.with_name(target.name + ".bak")
        backup.write_bytes(target.read_bytes())
    tmp = target.with_name(target.name + ".tmp")
    try:
        tmp.write_text(yaml.safe_dump(merged, allow_unicode=True, sort_keys=False),
                       encoding="utf-8")
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)
    return target
