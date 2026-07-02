"""
Converte o payload bruto de um processo (retorno de DataJudClient.buscar_processo)
em um conjunto de KPIs estruturados.

IMPORTANTE — limitações conhecidas da API Pública DataJud, documentadas para
não gerar falsa confiança nos números:

1. O payload NÃO traz `partes` nem `advogados` de forma confiável (proteção
   LGPD). Portanto `advogado` responsável por um processo só pode vir do teu
   config/advogados.json (mapeamento manual) ou da pipeline de OCR/RAG.
2. Não existe um campo estruturado "resultado do julgamento" (procedente/
   improcedente). A classificação de "decisão favorável" abaixo é HEURÍSTICA,
   baseada em palavras-chave no campo `nome` de cada movimento — não é
   juridicamente autoritativa e deve ser validada por amostragem antes de
   virar métrica de desempenho oficial.
3. A base é atualizada por lote pelos tribunais, não em tempo real — pode
   haver defasagem de horas a dias em `data_ultima_movimentacao`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

# Palavras-chave para classificar movimentos (case-insensitive, em português).
# Ajuste/expanda conforme validar contra os processos reais do escritório.
KEYWORDS_PETICAO = ["petição", "peticao"]
KEYWORDS_DECISAO = ["decisão", "decisao", "sentença", "sentenca", "julgamento", "acórdão", "acordao"]
KEYWORDS_FAVORAVEL = ["procedência", "procedencia", "homologação", "homologacao", "provimento", "deferido", "deferimento"]
KEYWORDS_DESFAVORAVEL = ["improcedência", "improcedencia", "indeferido", "indeferimento", "extinção sem resolução", "extincao sem resolucao"]
KEYWORDS_PRAZO = ["decurso de prazo"]
KEYWORDS_ENCERRAMENTO = ["trânsito em julgado", "transito em julgado", "arquivamento definitivo", "baixa definitiva"]
KEYWORDS_DISTRIBUICAO = ["distribuição", "distribuicao"]


def _parse_dt(value: str) -> datetime | None:
    """
    Converte datas do DataJud, que aparecem em dois formatos distintos:
    - ISO 8601 com milissegundos, usado em `movimentos[].dataHora`
      (ex.: "2018-02-06T09:48:30.000Z")
    - String compacta sem separadores, usada em `dataAjuizamento`
      (ex.: "20180206094830")
    """
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        pass
    try:
        return datetime.strptime(value, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _contains_any(texto: str, termos: list[str]) -> bool:
    texto_lower = texto.lower()
    return any(termo in texto_lower for termo in termos)


@dataclass
class ProcessoKPI:
    numero_processo: str
    advogado: str
    classe: str | None = None
    vara: str | None = None
    codigo_municipio_ibge: int | None = None
    tribunal: str | None = None
    grau: str | None = None
    assuntos: list[str] = field(default_factory=list)
    nivel_sigilo: int | None = None

    data_ajuizamento: datetime | None = None
    data_distribuicao: datetime | None = None
    data_ultima_movimentacao: datetime | None = None

    total_movimentacoes: int = 0
    total_peticoes: int = 0
    total_decisoes: int = 0
    decisoes_favoraveis: int = 0
    decisoes_desfavoraveis: int = 0
    prazos_decorridos: int = 0
    status_processo: str = "Em andamento"

    erro: str | None = None

    @property
    def dias_desde_ultima_movimentacao(self) -> int | None:
        if not self.data_ultima_movimentacao:
            return None
        agora = datetime.now(timezone.utc)
        return (agora - self.data_ultima_movimentacao).days

    def to_dict(self) -> dict[str, Any]:
        return {
            "numero_processo": self.numero_processo,
            "advogado": self.advogado,
            "classe": self.classe,
            "vara": self.vara,
            "tribunal": self.tribunal,
            "grau": self.grau,
            "assuntos": ", ".join(self.assuntos),
            "data_ajuizamento": self.data_ajuizamento,
            "data_distribuicao": self.data_distribuicao,
            "data_ultima_movimentacao": self.data_ultima_movimentacao,
            "dias_desde_ultima_movimentacao": self.dias_desde_ultima_movimentacao,
            "total_movimentacoes": self.total_movimentacoes,
            "total_peticoes": self.total_peticoes,
            "total_decisoes": self.total_decisoes,
            "decisoes_favoraveis": self.decisoes_favoraveis,
            "decisoes_desfavoraveis": self.decisoes_desfavoraveis,
            "prazos_decorridos": self.prazos_decorridos,
            "status_processo": self.status_processo,
            "erro": self.erro,
        }


def extrair_kpis(raw: dict[str, Any], advogado: str) -> ProcessoKPI:
    """Recebe o `_source` bruto de um processo e devolve um ProcessoKPI."""

    movimentos = raw.get("movimentos", []) or []

    kpi = ProcessoKPI(
        numero_processo=raw.get("numeroProcesso", ""),
        advogado=advogado,
        classe=(raw.get("classe") or {}).get("nome"),
        vara=(raw.get("orgaoJulgador") or {}).get("nome"),
        codigo_municipio_ibge=(raw.get("orgaoJulgador") or {}).get("codigoMunicipioIBGE"),
        tribunal=raw.get("tribunal"),
        grau=raw.get("grau"),
        assuntos=[a.get("nome", "") for a in raw.get("assuntos", []) if a.get("nome")],
        nivel_sigilo=raw.get("nivelSigilo"),
        data_ajuizamento=_parse_dt(raw.get("dataAjuizamento", "")),
        total_movimentacoes=len(movimentos),
    )

    datas_movimentos: list[datetime] = []

    for mov in movimentos:
        nome = mov.get("nome", "") or ""
        dt = _parse_dt(mov.get("dataHora", ""))
        if dt:
            datas_movimentos.append(dt)

        if _contains_any(nome, KEYWORDS_DISTRIBUICAO) and kpi.data_distribuicao is None:
            kpi.data_distribuicao = dt

        if _contains_any(nome, KEYWORDS_PETICAO):
            kpi.total_peticoes += 1

        if _contains_any(nome, KEYWORDS_DECISAO):
            kpi.total_decisoes += 1
            if _contains_any(nome, KEYWORDS_FAVORAVEL):
                kpi.decisoes_favoraveis += 1
            elif _contains_any(nome, KEYWORDS_DESFAVORAVEL):
                kpi.decisoes_desfavoraveis += 1

        if _contains_any(nome, KEYWORDS_PRAZO):
            kpi.prazos_decorridos += 1

        if _contains_any(nome, KEYWORDS_ENCERRAMENTO):
            kpi.status_processo = "Encerrado"

    if datas_movimentos:
        kpi.data_ultima_movimentacao = max(datas_movimentos)
    if kpi.data_distribuicao is None:
        kpi.data_distribuicao = kpi.data_ajuizamento

    return kpi


def erro_kpi(numero_processo: str, advogado: str, mensagem: str) -> ProcessoKPI:
    """KPI 'vazio' para processos que falharam na consulta (erro de rede, 404 etc.)."""
    return ProcessoKPI(numero_processo=numero_processo, advogado=advogado, erro=mensagem)
