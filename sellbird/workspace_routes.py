"""Dashboard routes for switching between self-hosted workspaces."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from sellbird import workspaces
from sellbird.workspace_home import current_home

router = APIRouter()


def _refuse(message: str, code: int = 400, **extra):
    return JSONResponse({"success": False, "message": message, **extra}, status_code=code)


def _user_only(request: Request):
    principal = getattr(request.state, "principal", "user")
    if principal != "user":
        return JSONResponse(
            {"error": "user_only",
             "message": "Only the user can do this, in the Sellbird dashboard."},
            status_code=403,
        )
    return None


async def _body(request: Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        return {}
    return body if isinstance(body, dict) else {}


def _current_id() -> str:
    return workspaces.workspace_id_for_home(current_home())


def _payload(current: str = "") -> dict:
    base = workspaces.base_root()
    active = workspaces.active_workspace(base).id
    current = current or _current_id()
    items = [ws.view(active=active, current=current)
             for ws in workspaces.list_workspaces(base)]
    return {"workspaces": items, "active": active, "current": current}


@router.get("/api/workspaces")
async def get_workspaces():
    try:
        return _payload()
    except workspaces.WorkspaceError as e:
        return _refuse(str(e), 500)


@router.post("/api/workspaces")
async def create_workspace_route(request: Request):
    refused = _user_only(request)
    if refused:
        return refused
    body = await _body(request)
    name = body.get("name")
    if not isinstance(name, str):
        return _refuse("Give the workspace a name.")
    try:
        workspace = workspaces.create_workspace(name)
        if body.get("activate") is True:
            workspaces.set_active_workspace(workspace.id)
    except workspaces.WorkspaceError as e:
        return _refuse(str(e))
    return {"success": True, "workspace": workspace.view(
        active=workspaces.active_workspace().id, current=workspace.id)}


@router.post("/api/workspaces/switch")
async def switch_workspace_route(request: Request):
    refused = _user_only(request)
    if refused:
        return refused
    body = await _body(request)
    ref = body.get("workspace", body.get("id", ""))
    if not isinstance(ref, str) or not ref.strip():
        return _refuse("Choose a workspace.")
    try:
        workspace = workspaces.set_active_workspace(ref)
    except workspaces.WorkspaceError as e:
        return _refuse(str(e), 404)
    return {"success": True, "workspace": workspace.view(
        active=workspace.id, current=workspace.id), **_payload(workspace.id)}


@router.get("/api/workspaces/current")
async def get_current_workspace():
    try:
        current = _current_id()
        workspace = workspaces.find_workspace(current) or workspaces.active_workspace()
        return {"workspace": workspace.view(
            active=workspaces.active_workspace().id, current=current)}
    except workspaces.WorkspaceError as e:
        return _refuse(str(e), 500)


@router.post("/api/workspaces/{workspace_id}/activate")
@router.post("/api/workspaces/{workspace_id}/switch")
async def activate_workspace_route(workspace_id: str, request: Request):
    refused = _user_only(request)
    if refused:
        return refused
    try:
        workspace = workspaces.set_active_workspace(workspace_id)
    except workspaces.WorkspaceError as e:
        return _refuse(str(e), 404)
    return {"success": True, "workspace": workspace.view(
        active=workspace.id, current=workspace.id), **_payload(workspace.id)}


@router.patch("/api/workspaces/{workspace_id}")
@router.post("/api/workspaces/{workspace_id}/rename")
async def rename_workspace_route(workspace_id: str, request: Request):
    refused = _user_only(request)
    if refused:
        return refused
    body = await _body(request)
    name = body.get("name")
    if not isinstance(name, str):
        return _refuse("Give the workspace a name.")
    try:
        workspace = workspaces.rename_workspace(workspace_id, name)
    except workspaces.WorkspaceNotFound as e:
        return _refuse(str(e), 404)
    except workspaces.WorkspaceError as e:
        return _refuse(str(e))
    return {"success": True, "workspace": workspace.view(active=workspaces.active_workspace().id,
                                                         current=_current_id())}


@router.delete("/api/workspaces/{workspace_id}")
@router.post("/api/workspaces/{workspace_id}/delete")
async def delete_workspace_route(workspace_id: str, request: Request):
    refused = _user_only(request)
    if refused:
        return refused
    try:
        workspace = workspaces.delete_workspace(workspace_id)
    except workspaces.WorkspaceNotFound as e:
        return _refuse(str(e), 404)
    except workspaces.WorkspaceError as e:
        return _refuse(str(e))
    return {"success": True, "deleted": workspace.id, **_payload()}
