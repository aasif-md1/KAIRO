"""GitHub App installations and repository discovery router (FR-I1)."""

from typing import Annotated
import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kairo_api.config import settings
from kairo_api.database import get_db
from kairo_api.dependencies.auth import get_current_user
from kairo_api.models.user import Installation, User

router = APIRouter(prefix="/installations", tags=["Installations"])


@router.get("")
async def list_installations(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """List GitHub App installations for current user."""
    stmt = select(Installation).where(Installation.user_id == current_user.id)
    res = await db.execute(stmt)
    installs = res.scalars().all()
    return [
        {
            "id": i.id,
            "github_installation_id": i.github_installation_id,
            "account_login": i.account_login,
        }
        for i in installs
    ]


@router.get("/github/repos")
async def list_user_github_repos(
    current_user: Annotated[User, Depends(get_current_user)],
):
    """List repositories accessible to the signed-in GitHub user (public + private)."""
    token = getattr(current_user, "github_access_token", None)
    if not token:
        return {"connected": False, "repos": []}

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.get(
            f"{settings.GITHUB_API_URL}/user/repos",
            params={
                "per_page": 100,
                "sort": "updated",
                "affiliation": "owner",
            },
            headers=headers,
        )
        if res.status_code == 401:
            return {"connected": False, "repos": []}
        if res.status_code != 200:
            return {"connected": True, "repos": [], "error": f"GitHub API returned {res.status_code}"}

        repos = res.json()
        owner_login = (current_user.login or "").lower()
        owned_repos = [
            r for r in repos
            if (not owner_login or r.get("owner", {}).get("login", "").lower() == owner_login)
            and not r.get("fork", False)
        ]
        return {
            "connected": True,
            "repos": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "full_name": r["full_name"],
                    "private": bool(r.get("private", False)),
                    "default_branch": r.get("default_branch", "main"),
                    "updated_at": r.get("updated_at"),
                }
                for r in owned_repos
            ],
        }


@router.get("/{installation_id}/repositories")
async def list_installation_repos(
    installation_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """List repositories accessible via installation (calls GitHub API)."""
    headers = {"Accept": "application/vnd.github+json"}
    token = getattr(current_user, "github_access_token", None)
    if token:
        headers["Authorization"] = f"Bearer {token}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.get(f"{settings.GITHUB_API_URL}/user/repos", headers=headers)
        if res.status_code == 200:
            repos = res.json()
            return [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "full_name": r["full_name"],
                    "private": r["private"],
                    "default_branch": r.get("default_branch", "main"),
                }
                for r in repos
            ]
        return []
