"""
Cache local simples (arquivo JSON por processo) para evitar consultas
repetidas ao DataJud a cada refresh do dashboard.

A base do DataJud é atualizada por lote pelos tribunais (defasagem de horas
a dias), então não há necessidade de reconsultar a cada carregamento de
página — o dashboard só bate na API quando o cache está ausente/expirado
ou quando o usuário pede atualização manual.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_TTL_SECONDS = 6 * 60 * 60  # 6 horas


def _cache_path(numero_processo: str) -> Path:
    numero_limpo = "".join(ch for ch in numero_processo if ch.isdigit())
    return CACHE_DIR / f"{numero_limpo}.json"


def get(numero_processo: str, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> dict[str, Any] | None:
    path = _cache_path(numero_processo)
    if not path.exists():
        return None

    entry = json.loads(path.read_text(encoding="utf-8"))
    idade = time.time() - entry["cached_at"]
    if idade > ttl_seconds:
        return None
    return entry["raw"]


def set(numero_processo: str, raw: dict[str, Any]) -> None:
    path = _cache_path(numero_processo)
    entry = {"cached_at": time.time(), "raw": raw}
    path.write_text(json.dumps(entry, ensure_ascii=False, default=str), encoding="utf-8")


def clear(numero_processo: str | None = None) -> None:
    if numero_processo:
        _cache_path(numero_processo).unlink(missing_ok=True)
    else:
        for f in CACHE_DIR.glob("*.json"):
            f.unlink()
