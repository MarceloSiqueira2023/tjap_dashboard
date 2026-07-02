from __future__ import annotations

import streamlit as st

from src import data_loader
from src.ficha_advogado import render_ficha

st.title("📊 Ficha de Desempenho Individual")

df = st.session_state.get("df_processos")
raw_por_processo = st.session_state.get("raw_processos", {})

if df is None or df.empty:
    st.info("Volte à **Visão Geral** e clique em **Carregar** primeiro.")
    st.stop()

config = data_loader.carregar_config()
advogados = config.get("advogados", [])

if not advogados:
    st.warning("Nenhum advogado cadastrado ainda. Use a aba **Cadastro de Advogados**.")
    st.stop()

with st.sidebar:
    st.markdown("### Selecione o profissional para auditoria:")
    nomes = [a["nome"] for a in advogados]
    nome_sel = st.selectbox("Advogado Ativo:", nomes)

advogado_sel = next(a for a in advogados if a["nome"] == nome_sel)

render_ficha(advogado_sel, df, raw_por_processo)
