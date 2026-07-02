from __future__ import annotations

import streamlit as st

from src import data_loader
from src.theme import section_header
from src.utils import caminho_foto_padrao, exibir_avatar

st.title("🗂️ Cadastro de Advogados")
st.caption(
    "Cadastre manualmente o advogado, a foto e os números de processo. "
    "Isso grava direto em config/advogados.json — a Ficha Individual e a "
    "Visão Geral já refletem essa lista automaticamente na próxima carga."
)

config = data_loader.carregar_config()
advogados = config.get("advogados", [])
nomes_existentes = [a["nome"] for a in advogados]

section_header("➕", "Adicionar ou Editar Advogado")

modo = st.radio(
    "O que você quer fazer?",
    ["Cadastrar novo", "Editar existente"],
    horizontal=True,
    label_visibility="collapsed",
)

if modo == "Editar existente" and nomes_existentes:
    nome_editar = st.selectbox("Selecione o advogado", nomes_existentes)
    advogado_atual = next(a for a in advogados if a["nome"] == nome_editar)
    nome_default = advogado_atual["nome"]
    processos_default = "\n".join(advogado_atual.get("processos", []))
else:
    if modo == "Editar existente":
        st.info("Nenhum advogado cadastrado ainda para editar.")
    nome_default = ""
    processos_default = ""

with st.form("form_advogado", clear_on_submit=False):
    nome = st.text_input("Nome completo do advogado", value=nome_default)

    caminho_padrao = caminho_foto_padrao(nome) if nome else "fotos/<nome>.png"
    st.caption(
        f"📷 Salve a foto em `{caminho_padrao}` (formato PNG) — o app detecta "
        "automaticamente pelo nome, sem precisar configurar nada aqui."
    )

    processos_texto = st.text_area(
        "Números de processo (um por linha)",
        value=processos_default,
        height=140,
        placeholder="0005182-76.2018.8.03.0001\n0002477-63.2022.8.03.0002",
    )

    if nome:
        st.write("**Pré-visualização:**")
        col_p, col_n = st.columns([1, 5])
        with col_p:
            exibir_avatar(nome, caminho_foto_padrao(nome), tamanho_px=64)
        with col_n:
            st.write(nome)

    col_salvar, col_remover = st.columns(2)
    salvar = col_salvar.form_submit_button("💾 Salvar", use_container_width=True)
    remover = col_remover.form_submit_button(
        "🗑️ Remover este advogado", use_container_width=True, type="secondary"
    )

if salvar:
    if not nome.strip():
        st.error("Informe o nome do advogado.")
    else:
        processos = [p.strip() for p in processos_texto.splitlines() if p.strip()]
        data_loader.upsert_advogado(
            nome=nome.strip(),
            processos=processos,
            foto=caminho_foto_padrao(nome.strip()),
        )
        st.success(f"Advogado **{nome}** salvo com {len(processos)} processo(s).")
        st.rerun()

if remover:
    if not nome.strip():
        st.error("Selecione/informe um advogado para remover.")
    else:
        data_loader.remover_advogado(nome.strip())
        st.success(f"Advogado **{nome}** removido.")
        st.rerun()

st.divider()

section_header("📋", "Advogados Cadastrados", "Lista atual de config/advogados.json")

if not advogados:
    st.info("Nenhum advogado cadastrado ainda.")
else:
    for adv in advogados:
        col_foto, col_info = st.columns([1, 8])
        with col_foto:
            exibir_avatar(adv["nome"], adv.get("foto"), tamanho_px=56)
        with col_info:
            st.markdown(f"**{adv['nome']}**")
            st.caption(f"{len(adv.get('processos', []))} processo(s) cadastrado(s)")
        st.divider()
