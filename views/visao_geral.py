from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from src import cache, data_loader
from src.theme import PALETTE, apply_dark_layout, kpi_card, section_header

load_dotenv()

API_KEY = os.getenv("API_KEY", "")

if "df_processos" not in st.session_state:
    st.session_state.df_processos = None
if "raw_processos" not in st.session_state:
    st.session_state.raw_processos = {}


def _carregar(forcar: bool) -> None:
    if not API_KEY:
        st.error(
            "API_KEY não configurada. Crie um arquivo `.env` na raiz do "
            "projeto com `API_KEY=sua_chave_publica` (veja .env.example)."
        )
        return

    progresso = st.progress(0, text="Iniciando consulta ao DataJud…")

    def callback(atual: int, total: int, numero: str) -> None:
        progresso.progress(atual / total, text=f"Consultando {numero} ({atual}/{total})")

    with st.spinner("Processando…"):
        df, raw = data_loader.carregar_dados(
            api_key=API_KEY, forcar_atualizacao=forcar, progress_callback=callback,
        )
    progresso.empty()
    st.session_state.df_processos = df
    st.session_state.raw_processos = raw


# ---------------------------------------------------------------------- #
# Sidebar
# ---------------------------------------------------------------------- #
with st.sidebar:
    st.markdown("### ⚖️ Gestão de Equipes")
    st.caption("Acompanhamento de desempenho via API Pública DataJud")

    col1, col2 = st.columns(2)
    if col1.button("🔄 Carregar", use_container_width=True):
        _carregar(forcar=False)
    if col2.button("♻️ Atualizar", use_container_width=True):
        _carregar(forcar=True)

    st.caption(
        "Dados vêm do cache local (6h) quando disponível. "
        "'Atualizar' ignora o cache e reconsulta a API."
    )

    if st.button("🗑️ Limpar cache local", use_container_width=True):
        cache.clear()
        st.success("Cache limpo.")

# ---------------------------------------------------------------------- #
# Conteúdo principal
# ---------------------------------------------------------------------- #
st.title("🏛️ Visão Geral — Desempenho de Colaboradores")

df = st.session_state.df_processos

if df is None:
    st.info("Clique em **Carregar** na barra lateral para consultar os processos configurados.")
    st.stop()

if df.empty:
    st.warning("Nenhum processo retornado. Verifique config/advogados.json.")
    st.stop()

com_erro = df[df["erro"].notna()]
if not com_erro.empty:
    with st.expander(f"⚠️ {len(com_erro)} processo(s) com erro na consulta"):
        st.dataframe(com_erro[["advogado", "numero_processo", "erro"]], hide_index=True)

agg = data_loader.agregar_por_advogado(df)

c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("👥", "Advogados", str(len(agg)), "Total de profissionais monitorados.")
with c2:
    kpi_card("📁", "Processos", str(int(agg["total_processos"].sum())), "Volume total sob acompanhamento.", color=PALETTE["blue"])
with c3:
    kpi_card("📝", "Petições", str(int(agg["total_peticoes"].sum())), "Petições protocoladas no período.", color=PALETTE["purple"])
with c4:
    kpi_card("⏳", "Prazos Decorridos", str(int(agg["prazos_decorridos"].sum())), "Movimentos de decurso de prazo registrados.", color=PALETTE["amber"])

st.write("")
section_header("📊", "Comparativo entre Advogados", "Volume de processos e petições, lado a lado.")

col_a, col_b = st.columns(2)
with col_a:
    fig = px.bar(
        agg.sort_values("total_processos"), x="total_processos", y="advogado",
        orientation="h", text="total_processos", color_discrete_sequence=[PALETTE["blue"]],
    )
    fig.update_layout(yaxis_title="", xaxis_title="", showlegend=False, title="Processos monitorados")
    apply_dark_layout(fig)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    fig = px.bar(
        agg.sort_values("total_peticoes"), x="total_peticoes", y="advogado",
        orientation="h", text="total_peticoes", color_discrete_sequence=[PALETTE["purple"]],
    )
    fig.update_layout(yaxis_title="", xaxis_title="", showlegend=False, title="Petições protocoladas")
    apply_dark_layout(fig)
    st.plotly_chart(fig, use_container_width=True)

if agg["taxa_exito_pct"].notna().any():
    fig = px.bar(
        agg.dropna(subset=["taxa_exito_pct"]).sort_values("taxa_exito_pct"),
        x="taxa_exito_pct", y="advogado", orientation="h", text="taxa_exito_pct",
        color_discrete_sequence=[PALETTE["green"]],
    )
    fig.update_layout(yaxis_title="", xaxis_title="% decisões favoráveis", showlegend=False,
                       title="Taxa de êxito em decisões (heurística)")
    apply_dark_layout(fig)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("⚠️ Classificação por palavra-chave nos movimentos — não é dado oficial do tribunal.")

st.write("")
section_header("📋", "Tabela Consolidada", "Todos os KPIs por advogado, num só lugar.")
st.dataframe(
    agg.style.format({"media_dias_sem_movimentacao": "{:.0f}", "taxa_exito_pct": "{:.1f}%"}, na_rep="—"),
    hide_index=True, use_container_width=True,
)

st.caption("💡 Abra **Ficha Individual** no menu lateral para o detalhamento processo a processo de cada advogado.")
