# Painel TJAP — Desempenho por Advogado

Dashboard local (Streamlit) para acompanhamento de processos judiciais do
TJAP por advogado, usando a API Pública DataJud (CNJ) como fonte de dados.

## Estrutura do projeto

```
tjap_dashboard/
├── app.py                       # Entrypoint: só monta a navegação (st.navigation)
├── views/
│   ├── visao_geral.py            # Comparativo entre todos os advogados
│   ├── ficha_individual.py       # Seleciona 1 advogado e chama render_ficha()
│   └── cadastro.py               # CRUD manual: nome, foto, processos
├── src/
│   ├── datajud_client.py         # Cliente HTTP da API DataJud (retry, erros)
│   ├── kpi_engine.py             # Parsing do payload bruto → KPIs por processo
│   ├── cache.py                  # Cache local em disco (JSON por processo)
│   ├── data_loader.py            # Orquestra client+cache+kpi_engine; CRUD da config
│   ├── ficha_advogado.py         # render_ficha(): a tela completa de 1 advogado
│   ├── theme.py                  # Paleta, CSS, cards, gauges, cabeçalhos
│   └── utils.py                  # Foto (caminho padrão + fallback), alertas
├── config/
│   └── advogados.json            # nome + foto + processos de cada advogado
├── fotos/                        # Fotos dos advogados (ver convenção abaixo)
├── data/cache/                   # Cache local (gitignored)
├── requirements.txt
└── .env.example
```

## Como funciona a navegação (sidebar)

O arquivo principal continua se chamando `app.py` (necessário pro deploy no
Streamlit Cloud), mas ele **não renderiza conteúdo** — só define as páginas
via `st.navigation()` com títulos customizados:

```python
st.Page("views/visao_geral.py", title="Visão Geral", icon="🏛️", default=True)
st.Page("views/ficha_individual.py", title="Ficha Individual", icon="📊")
st.Page("views/cadastro.py", title="Cadastro de Advogados", icon="🗂️")
```

Por isso a barra lateral mostra "Visão Geral", "Ficha Individual" e "Cadastro
de Advogados" em vez de "app" — o rótulo não depende mais do nome do arquivo.

## Como funciona a Ficha Individual (reuso via função)

Toda a tela de um advogado — cards, gauges, gráficos, tabela de auditoria —
é produzida por uma única função, `render_ficha()` em `src/ficha_advogado.py`.
`views/ficha_individual.py` só escolhe qual advogado (via `st.selectbox`) e
chama:

```python
render_ficha(advogado_selecionado, df, raw_por_processo)
```

**Para "criar" a ficha de um novo advogado não é preciso escrever nada em
Python.** Basta:

1. Cadastrar o advogado pela aba **Cadastro de Advogados** (nome + números
   de processo) — ou editar `config/advogados.json` direto.
2. Salvar a foto dele em `fotos/<Nome Exato Como No Cadastro>.png`.

A tela é montada automaticamente a partir disso.

## Convenção de fotos

`fotos/<nome>.png`, onde `<nome>` é **exatamente** o nome cadastrado (mesma
grafia/maiúsculas). Exemplo: advogado "GABRIELA DE SOUZA MARTINS" →
`fotos/GABRIELA DE SOUZA MARTINS.png`. Se o arquivo não existir, o painel
mostra automaticamente um círculo com as iniciais do nome — nada quebra.

## Linha do tempo de movimentações

Nas tabelas de processos (Painel de Auditoria e "Ver todos os processos"),
clique numa linha para abrir um modal com a linha do tempo completa daquele
processo (todas as movimentações do array `movimentos` do DataJud, mais
recente primeiro). Isso depende do payload bruto estar em cache na sessão —
se você limpou o cache ou nunca carregou aquele processo, o app avisa e pede
pra recarregar.

## O que este projeto NÃO faz (limitações da fonte de dados)

- **Não identifica partes nem advogados automaticamente.** A API Pública
  DataJud não expõe esses campos de forma confiável (proteção de dados/LGPD).
  O vínculo "advogado → processos" é mantido manualmente (Cadastro).
- **"Êxito em Decisões" é heurístico**, baseado em palavras-chave no nome dos
  movimentos processuais — não é dado estruturado do tribunal. Validar por
  amostragem antes de usar como métrica oficial.
- **Não traz valores financeiros** (valor da causa, valor recuperado,
  depósitos judiciais) nem dados de busca e apreensão de veículos — isso é
  conteúdo de petições/decisões, não metadado processual, e continua
  dependendo da pipeline de OCR/RAG no n8n.
- **Defasagem de atualização**: o DataJud é atualizado por lote pelos
  tribunais, não em tempo real.

## Setup

### 1. Pré-requisitos
- Python 3.12
- Uma API Key pública do DataJud: https://datajud-wiki.cnj.jus.br/api-publica/

### 2. Ambiente virtual

```bash
cd tjap_dashboard
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configurar a API Key

```bash
cp .env.example .env
```

Edite `.env` e cole sua chave:

```
API_KEY=sua_chave_publica_aqui
```

### 4. Cadastrar advogados

Pela interface (aba **Cadastro de Advogados**) ou editando
`config/advogados.json` diretamente. Não esqueça de salvar as fotos em
`fotos/<nome>.png`.

### 5. Rodar o dashboard

```bash
streamlit run app.py
```

Use **Carregar** na Visão Geral para consultar os processos pela primeira
vez, e **Atualizar** para ignorar o cache e reconsultar a API.

## Deploy no Streamlit Cloud

- Main file path: `app.py`
- Secrets: adicione `API_KEY = "sua_chave"` em Settings → Secrets (o app lê
  via `os.getenv`, e o Streamlit Cloud injeta secrets como variáveis de
  ambiente automaticamente quando declaradas nesse formato TOML).
- Lembre de subir a pasta `fotos/` com as imagens reais no repositório (ou
  usar Git LFS se os arquivos forem grandes).

## Próximos passos sugeridos

1. Validar a heurística de "Êxito em Decisões" contra uma amostra real e
   ajustar as listas de palavras-chave em `src/kpi_engine.py`.
2. Cruzar este painel com a pipeline de OCR/RAG do n8n (Pinecone) para os
   KPIs financeiros e de resultado de mérito que o DataJud não fornece.
3. Se o volume de processos crescer muito, trocar o cache em arquivo JSON
   por SQLite.
