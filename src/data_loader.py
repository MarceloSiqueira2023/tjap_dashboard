from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import pandas as pd

from . import cache
from .datajud_client import DataJudClient, DataJudError
from .kpi_engine import erro_kpi, extrair_kpis

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "advogados.json"


def carregar_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def salvar_config(config: dict) -> None:
    CONFIG_PATH.write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def upsert_advogado(nome: str, processos: list[str], foto: str | None = None) -> None:
    """Adiciona um novo advogado ou atualiza um existente (match por nome)."""
    config = carregar_config()
    advogados = config.setdefault("advogados", [])

    entrada = {"nome": nome, "processos": processos}
    if foto:
        entrada["foto"] = foto

    for i, adv in enumerate(advogados):
        if adv["nome"] == nome:
            advogados[i] = entrada
            break
    else:
        advogados.append(entrada)

    salvar_config(config)


def remover_advogado(nome: str) -> None:
    config = carregar_config()
    config["advogados"] = [a for a in config.get("advogados", []) if a["nome"] != nome]
    salvar_config(config)


def carregar_dados(
    api_key: str,
    forcar_atualizacao: bool = False,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    """
    Consulta (ou lê do cache) todos os processos de todos os advogados
    configurados e devolve:
    - um DataFrame com uma linha por processo (KPIs já extraídos)
    - um dicionário numero_processo -> payload bruto do DataJud (usado para
      montar a linha do tempo de movimentações sob demanda)

    progress_callback(atual, total, numero_processo) permite atualizar uma
    barra de progresso no Streamlit durante consultas longas.
    """
    config = carregar_config()
    tribunal = config.get("tribunal", "tjap")
    client = DataJudClient(api_key=api_key, tribunal=tribunal)

    advogados = config.get("advogados", [])
    tarefas = [
        (adv["nome"], numero)
        for adv in advogados
        for numero in adv.get("processos", [])
    ]

    linhas = []
    raw_por_processo: dict[str, dict] = {}
    total = len(tarefas)
    for i, (advogado, numero) in enumerate(tarefas, start=1):
        if progress_callback:
            progress_callback(i, total, numero)

        raw = None if forcar_atualizacao else cache.get(numero)
        if raw is None:
            try:
                raw = client.buscar_processo(numero)
                cache.set(numero, raw)
            except DataJudError as exc:
                linhas.append(erro_kpi(numero, advogado, str(exc)).to_dict())
                continue

        raw_por_processo[numero] = raw
        kpi = extrair_kpis(raw, advogado=advogado)
        linhas.append(kpi.to_dict())

    return pd.DataFrame(linhas), raw_por_processo


def agregar_por_advogado(df: pd.DataFrame) -> pd.DataFrame:
    """Consolida KPIs por processo em métricas por advogado."""
    if df.empty:
        return df

    validos = df[df["erro"].isna()].copy()
    com_erro = df[df["erro"].notna()]

    agrupado = validos.groupby("advogado").agg(
        total_processos=("numero_processo", "count"),
        processos_encerrados=("status_processo", lambda s: (s == "Encerrado").sum()),
        total_peticoes=("total_peticoes", "sum"),
        total_decisoes=("total_decisoes", "sum"),
        decisoes_favoraveis=("decisoes_favoraveis", "sum"),
        decisoes_desfavoraveis=("decisoes_desfavoraveis", "sum"),
        prazos_decorridos=("prazos_decorridos", "sum"),
        media_dias_sem_movimentacao=("dias_desde_ultima_movimentacao", "mean"),
    ).reset_index()

    agrupado["taxa_exito_pct"] = agrupado.apply(
        lambda row: round(100 * row["decisoes_favoraveis"] / row["total_decisoes"], 1)
        if row["total_decisoes"] > 0
        else None,
        axis=1,
    )

    if not com_erro.empty:
        erros_por_advogado = com_erro.groupby("advogado").size().rename("processos_com_erro")
        agrupado = agrupado.merge(erros_por_advogado, on="advogado", how="left")
        agrupado["processos_com_erro"] = agrupado["processos_com_erro"].fillna(0).astype(int)
    else:
        agrupado["processos_com_erro"] = 0

    return agrupado
