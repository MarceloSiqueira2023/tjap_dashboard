"""
Ficha de Desempenho Individual — função reutilizável.

Esta é a peça central pedida: para "criar" a tela de um novo advogado não é
necessário escrever nenhum código novo. Basta ele existir em
config/advogados.json (nome + foto + lista de processos) que `render_ficha`
monta a tela inteira a partir dos dados.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from .theme import PALETTE, apply_dark_layout, gauge_chart, kpi_card, section_header
from .utils import alerta_estagnacao, exibir_avatar

LIMITE_ALERTA_DIAS = 180
LIMITE_RISCO_DIAS = 365


@st.dialog("📅 Linha do Tempo do Processo", width="large")
def _dialog_timeline(numero_processo: str, movimentos: list[dict]) -> None:
    st.markdown(f"**Processo:** `{numero_processo}`")
    st.caption(
        f"{len(movimentos)} movimentações registradas na base do DataJud, "
        "da mais recente para a mais antiga."
    )

    if not movimentos:
        st.info("Nenhuma movimentação encontrada para este processo.")
        return

    def _chave_data(mov: dict) -> str:
        return mov.get("dataHora", "") or ""

    movimentos_ordenados = sorted(movimentos, key=_chave_data, reverse=True)

    html = ['<div class="timeline">']
    for mov in movimentos_ordenados:
        dt_raw = mov.get("dataHora", "")
        try:
            dt_fmt = datetime.fromisoformat(dt_raw.replace("Z", "+00:00")).strftime(
                "%d/%m/%Y às %H:%M"
            )
        except ValueError:
            dt_fmt = dt_raw

        nome = mov.get("nome", "Movimento sem descrição")
        complementos = mov.get("complementosTabelados", []) or []
        comp_txt = " · ".join(c.get("nome", "") for c in complementos if c.get("nome"))

        html.append(
            f"""
            <div class="timeline-item">
                <div class="timeline-dot"></div>
                <div class="timeline-date">{dt_fmt}</div>
                <div class="timeline-title">{nome}</div>
                {f'<div class="timeline-sub">{comp_txt}</div>' if comp_txt else ""}
            </div>
            """
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def _tabela_selecionavel(df_show: pd.DataFrame, raw_por_processo: dict, key: str) -> None:
    """Renderiza uma tabela onde clicar numa linha abre a timeline do processo."""
    evento = st.dataframe(
        df_show,
        hide_index=True,
        use_container_width=True,
        on_select="rerun",
        selection_mode="single-row",
        key=key,
    )
    linhas = []
    if evento and getattr(evento, "selection", None):
        linhas = evento.selection.get("rows", []) if isinstance(evento.selection, dict) else evento.selection.rows

    if linhas:
        numero = df_show.iloc[linhas[0]]["numero_processo"]
        raw = raw_por_processo.get(numero)
        if raw:
            _dialog_timeline(numero, raw.get("movimentos", []) or [])
        else:
            st.warning(
                "Dados brutos desse processo não estão em cache nesta sessão. "
                "Clique em Carregar/Forçar atualização na Visão Geral."
            )


def render_ficha(advogado: dict, df: pd.DataFrame, raw_por_processo: dict) -> None:
    """
    Renderiza a ficha de desempenho completa de um advogado.

    advogado: dict vindo de config/advogados.json -> {"nome", "foto", "processos"}
    df: DataFrame completo (todos os advogados) já com KPIs extraídos
    raw_por_processo: dict numero_processo -> payload bruto do DataJud
    """
    nome = advogado["nome"]
    foto = advogado.get("foto")

    df_adv = df[df["advogado"] == nome].copy()
    df_validos = df_adv[df_adv["erro"].isna()].copy()
    df_erro = df_adv[df_adv["erro"].notna()]

    # ------------------------------------------------------------------ #
    # Cabeçalho: foto + nome + contagem
    # ------------------------------------------------------------------ #
    col_foto, col_info = st.columns([1, 6])
    with col_foto:
        exibir_avatar(nome, foto)
    with col_info:
        st.markdown(f'<div class="advogado-nome">{nome}</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="advogado-sub">{len(df_adv)} processo(s) monitorado(s) via API Pública DataJud — TJAP</div>',
            unsafe_allow_html=True,
        )

    if df_adv.empty:
        st.info("Nenhum processo configurado para este advogado ainda.")
        return

    if not df_validos.empty:
        stagnados_alerta = int(
            df_validos["dias_desde_ultima_movimentacao"].between(
                LIMITE_ALERTA_DIAS, LIMITE_RISCO_DIAS, inclusive="right"
            ).sum()
        )
        stagnados_risco = int(
            (df_validos["dias_desde_ultima_movimentacao"] > LIMITE_RISCO_DIAS).sum()
        )
    else:
        stagnados_alerta = stagnados_risco = 0

    st.write("")

    # ------------------------------------------------------------------ #
    # Linha de KPI cards
    # ------------------------------------------------------------------ #
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card(
            "📁", "Estoque Ativo", str(len(df_adv)),
            "Volume total de processos sob acompanhamento.",
        )
    with c2:
        kpi_card(
            "⚠️", f"Alerta de Impulso (+{LIMITE_ALERTA_DIAS} dias)", f"{stagnados_alerta} proc.",
            "Processos parados que pedem atenção, mas ainda longe do limite crítico.",
            color=PALETTE["amber"],
        )
    with c3:
        kpi_card(
            "🚨", f"Risco Crítico (+{LIMITE_RISCO_DIAS} dias)", f"{stagnados_risco} proc.",
            "Processos sem nenhuma movimentação há mais de um ano.",
            color=PALETTE["red"] if stagnados_risco else PALETTE["green"],
        )
    with c4:
        total_peticoes = int(df_validos["total_peticoes"].sum()) if not df_validos.empty else 0
        kpi_card(
            "📝", "Petições Protocoladas", str(total_peticoes),
            "Soma de petições em todos os processos deste advogado.",
            color=PALETTE["blue"],
        )

    st.write("")

    # ------------------------------------------------------------------ #
    # Gauges
    # ------------------------------------------------------------------ #
    if not df_validos.empty:
        pct_encerrados = 100 * (df_validos["status_processo"] == "Encerrado").mean()

        com_decisao = df_validos[df_validos["total_decisoes"] > 0]
        taxa_exito = (
            100 * com_decisao["decisoes_favoraveis"].sum() / com_decisao["total_decisoes"].sum()
            if not com_decisao.empty and com_decisao["total_decisoes"].sum() > 0
            else 0
        )

        pct_ativos_recente = 100 * (
            df_validos["dias_desde_ultima_movimentacao"] <= 90
        ).mean()

        g1, g2, g3 = st.columns(3)
        with g1:
            st.plotly_chart(
                gauge_chart(round(pct_encerrados, 1), "Taxa de Resolução", color=PALETTE["green"]),
                use_container_width=True,
            )
            st.caption("Percentual de processos já encerrados (trânsito em julgado/arquivamento).")
        with g2:
            st.plotly_chart(
                gauge_chart(round(taxa_exito, 1), "Êxito em Decisões", color=PALETTE["blue"]),
                use_container_width=True,
            )
            st.caption("⚠️ Heurística por palavra-chave nos movimentos — validar por amostragem.")
        with g3:
            st.plotly_chart(
                gauge_chart(round(pct_ativos_recente, 1), "Atividade Recente (90d)", color=PALETTE["amber"]),
                use_container_width=True,
            )
            st.caption("Percentual da carteira com movimentação nos últimos 90 dias.")

    st.write("")

    # ------------------------------------------------------------------ #
    # Produtividade + Status
    # ------------------------------------------------------------------ #
    col_a, col_b = st.columns(2)

    with col_a:
        section_header(
            "⚡", "Produtividade Interna",
            "Volume de atos processuais praticados neste conjunto de processos.",
        )
        if not df_validos.empty:
            dados_prod = pd.DataFrame(
                {
                    "métrica": ["Petições Protocoladas", "Decisões Registradas"],
                    "quantidade": [
                        int(df_validos["total_peticoes"].sum()),
                        int(df_validos["total_decisoes"].sum()),
                    ],
                }
            )
            fig = px.bar(
                dados_prod, x="quantidade", y="métrica", orientation="h",
                text="quantidade", color="métrica",
                color_discrete_sequence=[PALETTE["blue"], PALETTE["purple"]],
            )
            fig.update_layout(showlegend=False, yaxis_title="", xaxis_title="")
            apply_dark_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    with col_b:
        section_header(
            "🛡️", "Status dos Processos",
            "Distribuição entre processos em andamento e encerrados.",
        )
        if not df_validos.empty:
            status_counts = df_validos["status_processo"].value_counts().reset_index()
            status_counts.columns = ["status", "quantidade"]
            fig = px.pie(
                status_counts, names="status", values="quantidade", hole=0.55,
                color="status",
                color_discrete_map={"Encerrado": PALETTE["green"], "Em andamento": PALETTE["blue"]},
            )
            apply_dark_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    st.write("")

    # ------------------------------------------------------------------ #
    # Painel de Auditoria — Processos Críticos (clicável -> timeline)
    # ------------------------------------------------------------------ #
    section_header(
        "🔍", "Painel de Auditoria — Processos Críticos",
        "Clique numa linha para abrir a linha do tempo completa do processo.",
    )

    if not df_erro.empty:
        with st.expander(f"⚠️ {len(df_erro)} processo(s) com erro na consulta"):
            st.dataframe(df_erro[["numero_processo", "erro"]], hide_index=True, use_container_width=True)

    if df_validos.empty:
        st.info("Sem processos válidos para auditar.")
        return

    linhas_criticas = []
    for _, row in df_validos.iterrows():
        alerta = alerta_estagnacao(row["dias_desde_ultima_movimentacao"])
        if alerta:
            emoji, label, _ = alerta
            linhas_criticas.append(
                {
                    "numero_processo": row["numero_processo"],
                    "status_de_atencao": f"{emoji} {label}",
                    "dias_sem_movimentacao": int(row["dias_desde_ultima_movimentacao"]),
                }
            )

    if linhas_criticas:
        df_criticos = pd.DataFrame(linhas_criticas).sort_values(
            "dias_sem_movimentacao", ascending=False
        )
        _tabela_selecionavel(df_criticos, raw_por_processo, key=f"auditoria_{nome}")
    else:
        st.success("Nenhum processo em alerta de estagnação para este advogado. 🎉")

    with st.expander("Ver todos os processos deste advogado"):
        _tabela_selecionavel(
            df_validos[
                [
                    "numero_processo", "classe", "vara", "status_processo",
                    "dias_desde_ultima_movimentacao", "total_peticoes", "total_decisoes",
                ]
            ],
            raw_por_processo,
            key=f"todos_{nome}",
        )
