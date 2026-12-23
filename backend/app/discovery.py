"""Public repository details and app-local, account-scoped favourites."""

import json
import time
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request

from app.integrations.github import ProviderError

Name = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-][A-Za-z0-9_-]{0,99}$")]
RepoName = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}$")]


def summary(data):
    return {
        "id": data["id"],
        "name": data["name"],
        "full_name": data["full_name"],
        "owner": data["owner"]["login"],
        "avatar_url": data["owner"].get("avatar_url", ""),
        "description": data.get("description") or "",
        "stars": data.get("stargazers_count", 0),
        "language": data.get("language"),
        "url": "https://github.com/" + data["full_name"],
    }


def credentials(store, cipher, current):
    """Authenticated account plus its decrypted upstream GitHub token."""

    def identity(request):
        user = current(request)
        if cipher is None:
            raise HTTPException(503, "GitHub connection is unavailable")
        with store.connect() as db:
            row = db.execute(
                "SELECT credentials FROM users WHERE github_id = ?",
                (user["github_id"],),
            ).fetchone()
        return user, json.loads(cipher.decrypt(row["credentials"].encode()))[
            "access_token"
        ]

    return identity


def discovery_router(store, provider, cipher, current, settings):
    router = APIRouter()
    identity = credentials(store, cipher, current)

    def read(token, path, **kwargs):
        try:
            return provider.read(token, path, **kwargs)
        except ProviderError as error:
            headers = (
                {"Retry-After": str(error.retry_after)} if error.retry_after else None
            )
            raise HTTPException(
                503,
                "GitHub is unavailable or rate limited. Try again later.",
                headers=headers,
            ) from None

    def repository(token, owner, name):
        if ".." in name:
            raise HTTPException(422, "Invalid repository name")
        data = read(token, f"/repos/{owner}/{name}", optional=True)
        if not data or data.get("private") is not False:
            raise HTTPException(404, "Public repository not found")
        return data

    @router.get("/projects/{owner}/{name}")
    def details(owner: Name, name: RepoName, request: Request):
        _, token = identity(request)
        data = repository(token, owner, name)
        path = "/repos/" + data["full_name"]
        languages = read(token, path + "/languages", optional=True) or {}
        releases = (
            read(token, path + "/releases", params={"per_page": 3}, optional=True) or []
        )
        readme = read(token, path + "/readme", raw=True, optional=True) or ""
        contributors = (
            read(token, path + "/contributors", params={"per_page": 12}, optional=True)
            or []
        )
        return {
            **summary(data),
            "languages": languages,
            "releases": [
                {
                    "name": r.get("name") or r["tag_name"],
                    "tag": r["tag_name"],
                    "published_at": r.get("published_at"),
                }
                for r in releases
            ],
            "readme": readme[: settings.max_readme_chars],
            "readme_truncated": len(readme) > settings.max_readme_chars,
            "contributors": [
                {
                    "login": c["login"],
                    "avatar_url": c.get("avatar_url", ""),
                    "contributions": c.get("contributions", 0),
                }
                for c in contributors
                if c.get("login")
            ],
        }

    @router.get("/favourites")
    def favourites(request: Request):
        user = current(request)
        with store.connect() as db:
            rows = db.execute(
                "SELECT metadata FROM favourites WHERE github_id = ? ORDER BY saved_at DESC",
                (user["github_id"],),
            ).fetchall()
        return {"items": [json.loads(row["metadata"]) for row in rows]}

    @router.put("/favourites/{owner}/{name}")
    def save(owner: Name, name: RepoName, request: Request):
        user, token = identity(request)
        data = summary(repository(token, owner, name))
        with store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            count = db.execute(
                "SELECT count(*) FROM favourites WHERE github_id = ?",
                (user["github_id"],),
            ).fetchone()[0]
            existing = db.execute(
                "SELECT 1 FROM favourites WHERE github_id = ? AND full_name = ?",
                (user["github_id"], data["full_name"]),
            ).fetchone()
            if count >= settings.max_favourites and not existing:
                raise HTTPException(
                    409, "Favourite limit reached. Remove a saved project first."
                )
            db.execute(
                "INSERT INTO favourites VALUES (?, ?, ?, ?) ON CONFLICT(github_id, full_name) DO UPDATE SET metadata=excluded.metadata",
                (user["github_id"], data["full_name"], json.dumps(data), time.time()),
            )
        return data

    @router.delete("/favourites/{owner}/{name}", status_code=204)
    def remove(owner: Name, name: RepoName, request: Request):
        user = current(request)
        with store.connect() as db:
            db.execute(
                "DELETE FROM favourites WHERE github_id = ? AND full_name = ?",
                (user["github_id"], owner + "/" + name),
            )

    return router
