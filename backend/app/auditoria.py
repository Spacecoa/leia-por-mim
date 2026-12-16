"""Log de auditoria em Postgres — rastro de cada atendimento para o piloto.

LGPD: o número do usuário é gravado como hash SHA-256, nunca em claro.
O conteúdo dos documentos não é armazenado — apenas metadados do atendimento.
"""
import hashlib
import os
from datetime import datetime, timezone

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/leiapormim")

DDL = """
CREATE TABLE IF NOT EXISTS atendimentos (
    id SERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL,
    numero_hash CHAR(64) NOT NULL,
    tipo_entrada TEXT NOT NULL,          -- texto | imagem | pdf | audio
    acao TEXT NOT NULL,                  -- saudacao | explicado | revisao_humana | ...
    tipo_decisao TEXT,
    citacoes_sem_respaldo JSONB
);
CREATE INDEX IF NOT EXISTS idx_atendimentos_ts ON atendimentos (ts);
"""


def hash_numero(numero: str) -> str:
    return hashlib.sha256(numero.encode()).hexdigest()


def registrar(numero: str, tipo_entrada: str, acao: str,
              tipo_decisao: str | None = None,
              citacoes_sem_respaldo: list | None = None,
              conexao=None) -> dict:
    """Grava um atendimento. `conexao` injetável para testes (mock/fake)."""
    registro = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "numero_hash": hash_numero(numero),
        "tipo_entrada": tipo_entrada,
        "acao": acao,
        "tipo_decisao": tipo_decisao,
        "citacoes_sem_respaldo": citacoes_sem_respaldo or [],
    }
    if conexao is None:
        try:
            import psycopg
        except ImportError:
            return registro  # sem driver/banco (ex.: testes): só retorna o registro
        with psycopg.connect(DATABASE_URL) as conn:
            conn.execute(DDL)
            conn.execute(
                "INSERT INTO atendimentos (ts, numero_hash, tipo_entrada, acao,"
                " tipo_decisao, citacoes_sem_respaldo)"
                " VALUES (%s, %s, %s, %s, %s, %s)",
                (registro["ts"], registro["numero_hash"], registro["tipo_entrada"],
                 registro["acao"], registro["tipo_decisao"],
                 psycopg.types.json.Jsonb(registro["citacoes_sem_respaldo"])),
            )
    return registro
