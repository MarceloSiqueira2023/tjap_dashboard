"""
Tema visual do painel: paleta de cores, CSS global e componentes de UI
reutilizáveis (cards de KPI, cabeçalhos de seção, gauges, timeline).

Centralizar aqui evita duplicar estilo entre as views (Visão Geral,
Ficha Individual, Cadastro) e mantém a identidade visual consistente
caso você queira ajustar cores no futuro — é só mexer em PALETTE.
"""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg": "#0B0E14",
    "card": "#141821",
    "card_border": "#232838",
    "text": "#E6E8EC",
    "muted": "#8B93A7",
    "green": "#22C55E",
    "amber": "#F5A623",
    "red": "#EF4444",
    "blue": "#4C8DFF",
    "purple": "#A78BFA",
}


def inject_css() -> None:
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {PALETTE["bg"]};
        }}

        /* ---- Cards de KPI ---- */
        .kpi-card {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["card_border"]};
            border-radius: 12px;
            padding: 18px 20px;
            height: 100%;
        }}
        .kpi-label {{
            font-size: 13px;
            color: {PALETTE["muted"]};
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 30px;
            font-weight: 700;
            color: {PALETTE["text"]};
            line-height: 1.1;
        }}
        .kpi-caption {{
            font-size: 12px;
            color: {PALETTE["muted"]};
            margin-top: 6px;
            font-style: italic;
        }}

        /* ---- Cabeçalho de seção (ícone + título colorido) ---- */
        .section-header {{
            font-size: 19px;
            font-weight: 700;
            color: {PALETTE["text"]};
            margin: 8px 0 2px 0;
        }}
        .section-caption {{
            font-size: 12px;
            color: {PALETTE["muted"]};
            font-style: italic;
            margin-bottom: 10px;
        }}

        /* ---- Cabeçalho do advogado (foto + nome) ---- */
        .advogado-nome {{
            font-size: 26px;
            font-weight: 700;
            color: {PALETTE["text"]};
            margin-bottom: 2px;
        }}
        .advogado-sub {{
            font-size: 13px;
            color: {PALETTE["muted"]};
        }}
        .foto-avatar {{
            width: 92px;
            height: 92px;
            border-radius: 50%;
            object-fit: cover;
            border: 2px solid {PALETTE["card_border"]};
        }}
        .foto-placeholder {{
            width: 92px;
            height: 92px;
            border-radius: 50%;
            background: {PALETTE["card"]};
            border: 2px solid {PALETTE["card_border"]};
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 28px;
            font-weight: 700;
            color: {PALETTE["muted"]};
        }}

        /* ---- Timeline de movimentações ---- */
        .timeline {{
            border-left: 2px solid {PALETTE["card_border"]};
            margin-left: 8px;
            padding-left: 20px;
        }}
        .timeline-item {{
            position: relative;
            padding-bottom: 18px;
        }}
        .timeline-dot {{
            position: absolute;
            left: -26px;
            top: 4px;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: {PALETTE["blue"]};
            border: 2px solid {PALETTE["bg"]};
        }}
        .timeline-date {{
            font-size: 12px;
            color: {PALETTE["muted"]};
        }}
        .timeline-title {{
            font-size: 14px;
            color: {PALETTE["text"]};
            font-weight: 600;
        }}
        .timeline-sub {{
            font-size: 12px;
            color: {PALETTE["muted"]};
        }}

        /* Deixa a tabela de auditoria com aparência de linhas clicáveis */
        div[data-testid="stDataFrame"] {{
            border-radius: 10px;
            overflow: hidden;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(icon: str, label: str, value: str, caption: str, color: str | None = None) -> None:
    cor = color or PALETTE["text"]
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{icon} {label}</div>
            <div class="kpi-value" style="color:{cor}">{value}</div>
            <div class="kpi-caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(icon: str, title: str, caption: str | None = None) -> None:
    st.markdown(f'<div class="section-header">{icon} {title}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="section-caption">{caption}</div>', unsafe_allow_html=True)


def gauge_chart(
    value: float,
    title: str,
    suffix: str = "%",
    max_value: float = 100,
    color: str = PALETTE["green"],
) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": suffix, "font": {"size": 26, "color": PALETTE["text"]}},
            gauge={
                "axis": {
                    "range": [0, max_value],
                    "tickcolor": PALETTE["muted"],
                    "tickfont": {"color": PALETTE["muted"], "size": 10},
                },
                "bar": {"color": color, "thickness": 0.3},
                "bgcolor": PALETTE["card"],
                "borderwidth": 0,
                "steps": [{"range": [0, max_value], "color": PALETTE["card_border"]}],
            },
        )
    )
    fig.update_layout(
        height=210,
        margin=dict(l=25, r=25, t=25, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": PALETTE["muted"]},
        title={"text": title, "font": {"size": 13, "color": PALETTE["muted"]}, "x": 0.5},
    )
    return fig


def apply_dark_layout(fig: go.Figure) -> go.Figure:
    """Aplica o template escuro padrão a gráficos de barra/pizza/etc."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": PALETTE["text"]},
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig
