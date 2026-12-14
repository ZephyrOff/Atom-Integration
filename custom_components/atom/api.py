"""Client de l'API HTTP d'Atom."""
from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

import aiohttp


class AtomError(Exception):
    """Erreur renvoyée par Atom."""


class AtomConnectionError(AtomError):
    """Atom est injoignable."""


class AtomAuthError(AtomError):
    """Jeton refusé (invalide, expiré, adresse non autorisée, lecture seule)."""


def parse_version(v: str) -> tuple[int, ...]:
    """« 0.2.4 » -> (0, 2, 4). Une version illisible vaut (0,)."""
    out: list[int] = []
    for part in (v or "").split("-")[0].split("."):
        if not part.isdigit():
            break
        out.append(int(part))
    return tuple(out) or (0,)


class AtomApi:
    """Appels à l'API d'un nœud Atom avec un jeton `atm_…`."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self._base = url.strip().rstrip("/")
        self._token = token

    @property
    def base_url(self) -> str:
        return self._base

    async def request(self, method: str, path: str, json: Any | None = None) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self._base}/api/{path}",
                json=json,
                headers={"Authorization": f"Bearer {self._token}"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                try:
                    data = await resp.json(content_type=None)
                except (aiohttp.ContentTypeError, ValueError):
                    data = None
                if resp.status in (401, 403):
                    msg = (data or {}).get("error") if isinstance(data, dict) else None
                    raise AtomAuthError(msg or f"accès refusé (HTTP {resp.status})")
                if resp.status >= 400:
                    msg = (data or {}).get("error") if isinstance(data, dict) else None
                    raise AtomError(msg or f"HTTP {resp.status}")
                return data
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise AtomConnectionError(str(err) or err.__class__.__name__) from err

    async def get(self, path: str) -> Any:
        return await self.request("GET", path)

    async def post(self, path: str, json: Any | None = None) -> Any:
        return await self.request("POST", path, json if json is not None else {})

    async def put(self, path: str, json: Any) -> Any:
        return await self.request("PUT", path, json)

    # ---- lecture -------------------------------------------------------

    async def fetch_all(self) -> dict[str, Any]:
        """Tout ce dont les entités ont besoin, en parallèle."""
        info, stats, health, clients, ups, ups_status, settings = await asyncio.gather(
            self.get("info"),
            self.get("stats"),
            self.get("health"),
            self.get("clients"),
            self.get("c/upstreams"),
            self.get("upstreams/status"),
            self.get("c/settings"),
        )
        main = next((s for s in settings if s.get("id") == "main"), {})
        return {
            "info": info,
            "stats": stats,
            "health": health,
            "clients": clients,
            "upstreams": sorted(ups, key=lambda u: u.get("order", 0)),
            "upstream_status": ups_status,
            "settings": main,
        }

    # ---- actions -------------------------------------------------------

    async def set_filtering(self, enabled: bool) -> None:
        """Active ou désactive le filtrage (le réglage est répliqué sur tous les nœuds)."""
        settings = next((s for s in await self.get("c/settings") if s.get("id") == "main"), None)
        if settings is None:
            raise AtomError("réglages introuvables")
        body = {k: v for k, v in settings.items() if k not in ("id", "updated_at")}
        body["filtering_enabled"] = enabled
        await self.put("c/settings/main", body)

    async def pause(self, minutes: int) -> None:
        """Pause du filtrage ; 0 = reprendre."""
        await self.post("pause", {"minutes": minutes})

    async def allow_domain(self, domain: str, minutes: int) -> None:
        await self.post("tempallow", {"domain": domain, "minutes": minutes})

    async def flush_cache(self) -> None:
        await self.post("cache/flush")

    async def refresh_lists(self) -> dict[str, Any]:
        return await self.post("lists/refresh")

    async def set_access(self, kind: str, ident: str, body: dict[str, Any]) -> None:
        """Enregistre le client (`clients`) ou le groupe (`groups`) avec ses blocages."""
        await self.put(f"c/{kind}/{quote(ident, safe='')}", body)

    async def log(self, limit: int, status: str = "") -> list[dict[str, Any]]:
        q = f"log?limit={int(limit)}"
        if status:
            q += f"&status={quote(status, safe='')}"
        return await self.get(q)

    async def check(self, domain: str, client: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"domain": domain}
        if client:
            body["client"] = client
        return await self.post("check", body)
