"""
Ponto de entrada do app (nome do arquivo mantido como app.py de propósito,
para simplificar o deploy no Streamlit Cloud). Este arquivo só monta a
navegação — o conteúdo de cada tela vive em views/.

Os rótulos exibidos na barra lateral são definidos explicitamente em
st.Page(title=...), então não dependem mais do nome do arquivo.
"""

from __future__ import annotations

import streamlit as st
import os

from src.theme import inject_css

st.set_page_config(
    page_title="Painel de Desempenho — TJAP",
    page_icon="⚖️",
    layout="wide",
)
inject_css()

# --- CABEÇALHO COM O LOGO ---
caminho_logo = "fotos/logo.png"

if os.path.exists(caminho_logo):
    # Criamos 3 colunas: as das pontas servem como margem (peso 1) e a do meio segura a imagem (peso 1)
    # Isso deixa a imagem centralizada e exatamente 3 vezes menor que a largura total
    col_esquerda, col_centro, col_direita = st.columns([1, 1, 1])
    
    with col_centro:
        # Corrigido para use_container_width conforme a nova versão do Streamlit
        st.image(caminho_logo, use_container_width=True)
else:
    # Fallback caso a foto não esteja na pasta ainda
    st.title("🏛️ AMORIM & LOURENÇO ADVOGADOS")

st.markdown("---") # Linha divisória elegante abaixo do logo

# --- CONFIGURAÇÃO DA NAVEGAÇÃO ---
paginas = [
    st.Page("views/visao_geral.py", title="Visão Geral", icon="🏛️", default=True),
    st.Page("views/ficha_individual.py", title="Ficha Individual", icon="📊"),
    st.Page("views/cadastro.py", title="Cadastro de Advogados", icon="🗂️"),
]

navegacao = st.navigation(paginas, position="sidebar")
navegacao.run()