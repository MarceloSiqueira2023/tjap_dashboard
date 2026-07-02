from __future__ import annotations

import re
from pathlib import Path

import streamlit as st

from .theme import PALETTE

FOTOS_DIR = Path(__file__).resolve().parent.parent / "fotos"


def caminho_foto_padrao(nome: str) -> str:
    """
    Convenção: a foto do advogado fica em fotos/<nome exato>.png
    (mesmo nome usado no config/advogados.json, só trocando espaços/caracteres
    inválidos em nome de arquivo pelo equivalente mais próximo).
    """
    nome_seguro = re.sub(r'[\\/:*?"<>|]', "", nome).strip()
    return f"fotos/{nome_seguro}.png"


def iniciais(nome: str) -> str:
    partes = nome.strip().split()
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][0].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def exibir_avatar(nome: str, caminho_foto: str | None, tamanho_px: int = 92) -> None:
    """Mostra a foto do advogado se o arquivo existir; senão, um círculo com iniciais."""
    caminho = Path(__file__).resolve().parent.parent / (caminho_foto or caminho_foto_padrao(nome))

    if caminho.exists():
        st.image(str(caminho), width=tamanho_px)
    else:
        st.markdown(
            f"""
            <div class="foto-placeholder" style="width:{tamanho_px}px;height:{tamanho_px}px;">
                {iniciais(nome)}
            </div>
            """,
            unsafe_allow_html=True,
        )


def alerta_estagnacao(dias: float | None) -> tuple[str, str, str] | None:
    """
    Classifica um processo por tempo sem movimentação.
    Retorna (emoji, rótulo, cor) ou None se não estiver em alerta.
    """
    if dias is None:
        return None
    if dias > 365:
        return ("🚨", f"Risco de Prescrição (+365 dias sem movimentação)", PALETTE["red"])
    if dias > 180:
        return ("⚠️", f"Alerta de Impulso (+180 dias estagnado)", PALETTE["amber"])
    return None
