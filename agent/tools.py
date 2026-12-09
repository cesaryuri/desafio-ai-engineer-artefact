import json
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import text
from langchain_core.tools import tool

FORBIDDEN_SQL_KEYWORDS = (
    " insert ",
    " update ",
    " delete ",
    " drop ",
    " alter ",
    " truncate ",
    " create ",
)


def _serialize_value(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    raise TypeError(f"Tipo não serializável em JSON: {type(obj).__name__}")


def _is_safe_select(sql: str) -> bool:
    normalized = f" {sql.strip().lower()} "
    if not sql.strip().lower().startswith("select"):
        return False
    return not any(keyword in normalized for keyword in FORBIDDEN_SQL_KEYWORDS)


def make_tools(db, vectorstore=None):
    """Cria as ferramentas de consulta estruturada (SQLite) e semântica (FAISS) para a loja."""

    @tool(parse_docstring=True)
    def query_sql(sql: str) -> str:
        """Executa uma leitura SQL no banco de dados da Empório da Música e devolve os registros encontrados.

        Args:
            sql: Instrução SQL de leitura (somente SELECT) para consultar catálogo, preços, estoque, promoções ou pedidos.

        Returns:
            Resultado em JSON com as colunas retornadas, linhas encontradas, contagem de registros e horário da consulta.
        """
        now_iso = datetime.now().isoformat()
        if not db:
            return json.dumps({"error": "Conexão com o banco de dados não inicializada.", "timestamp": now_iso})
        if not _is_safe_select(sql):
            return json.dumps({"error": "Apenas consultas SELECT são permitidas.", "timestamp": now_iso})

        try:
            with db._engine.connect() as conn:
                result = conn.execute(text(sql))
                columns = list(result.keys())
                rows = [list(row) for row in result.fetchall()]
            return json.dumps(
                {"columns": columns, "rows": rows, "rowcount": len(rows), "timestamp": now_iso},
                ensure_ascii=False,
                default=_serialize_value,
            )
        except Exception as exc:
            return json.dumps({"error": str(exc), "sql": sql, "timestamp": now_iso}, ensure_ascii=False)

    @tool(parse_docstring=True)
    def search_store_policies(query: str) -> str:
        """Consulta as diretrizes oficiais da Empório da Música por busca semântica no índice FAISS.

        Args:
            query: Dúvida ou termo sobre regulamentos da loja, frete, prazos, arrependimento, trocas, garantia, pagamentos ou canais de atendimento.

        Returns:
            Trechos recuperados do documento de políticas em JSON juntamente com a contagem e o horário da consulta.
        """
        now_iso = datetime.now().isoformat()
        if not vectorstore:
            return json.dumps({"error": "Índice de políticas da loja não inicializado.", "timestamp": now_iso})

        try:
            docs = vectorstore.similarity_search(query, k=4)
            chunks = [doc.page_content for doc in docs]
            return json.dumps(
                {"query": query, "chunks": chunks, "rowcount": len(chunks), "timestamp": now_iso},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"error": str(exc), "query": query, "timestamp": now_iso}, ensure_ascii=False)

    return [query_sql, search_store_policies]
