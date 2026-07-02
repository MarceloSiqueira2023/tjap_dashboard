"""
Cliente para a API Pública do DataJud (CNJ).

Documentação oficial: https://datajud-wiki.cnj.jus.br/api-publica/
Cada tribunal possui um índice próprio no Elasticsearch. Este cliente já vem
configurado para o TJAP, mas o mapeamento pode ser estendido para outros
tribunais em TRIBUNAL_ENDPOINTS.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

BASE_URL = "https://api-publica.datajud.cnj.jus.br"

# Mapeamento tribunal -> índice do Elasticsearch. Adicione outros tribunais
# aqui conforme necessário (ex.: "tjsp": "api_publica_tjsp").
TRIBUNAL_ENDPOINTS = {
    "tjap": "api_publica_tjap",
}


class DataJudError(Exception):
    """Erro genérico de comunicação com a API DataJud."""


class DataJudAuthError(DataJudError):
    """Chave de API ausente, inválida ou expirada."""


class DataJudNotFoundError(DataJudError):
    """Processo não encontrado na base do tribunal consultado."""


@dataclass
class DataJudClient:
    api_key: str
    tribunal: str = "tjap"
    timeout: int = 20

    def __post_init__(self) -> None:
        if not self.api_key:
            raise DataJudAuthError(
                "API_KEY do DataJud não configurada. Defina a variável de "
                "ambiente API_KEY (ver .env.example)."
            )
        indice = TRIBUNAL_ENDPOINTS.get(self.tribunal.lower())
        if indice is None:
            raise DataJudError(
                f"Tribunal '{self.tribunal}' não mapeado em TRIBUNAL_ENDPOINTS."
            )
        self._url = f"{BASE_URL}/{indice}/_search"
        self._headers = {
            "Authorization": f"ApiKey {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(
        reraise=True,
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(
            (requests.ConnectionError, requests.Timeout, DataJudError)
        ),
    )
    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = requests.post(
            self._url,
            headers=self._headers,
            json=payload,
            timeout=self.timeout,
        )

        if response.status_code == 401:
            raise DataJudAuthError("API Key rejeitada pelo DataJud (401).")
        if response.status_code == 429:
            # Respeita rate limit antes de deixar o tenacity tentar de novo
            time.sleep(2)
            raise DataJudError("Rate limit atingido (429). Tentando novamente.")
        if response.status_code >= 500:
            raise DataJudError(f"Erro no servidor DataJud ({response.status_code}).")
        if response.status_code != 200:
            raise DataJudError(
                f"Resposta inesperada ({response.status_code}): {response.text[:300]}"
            )

        return response.json()

    def buscar_processo(self, numero_processo: str) -> dict[str, Any]:
        """
        Busca um processo pelo número CNJ (com ou sem máscara/pontuação).
        Retorna o `_source` do primeiro hit encontrado.
        """
        numero_limpo = "".join(ch for ch in numero_processo if ch.isdigit())
        payload = {"query": {"match": {"numeroProcesso": numero_limpo}}}
        data = self._post(payload)

        hits = data.get("hits", {}).get("hits", [])
        if not hits:
            raise DataJudNotFoundError(
                f"Processo {numero_processo} não encontrado no {self.tribunal.upper()}."
            )
        return hits[0]["_source"]
