"""Auditoria do Leia por Mim — wrapper sobre colosso_core.auditoria.

A tabela é compartilhada (`eventos`, campo app="leia-por-mim"); este módulo
só traduz a assinatura histórica do projeto para a do núcleo.
"""
from colosso_core.auditoria import registrar as _registrar, hash_numero

APP = "leia-por-mim"


def registrar(numero: str, tipo_entrada: str, acao: str,
              tipo_decisao: str | None = None,
              citacoes_sem_respaldo: list | None = None,
              conexao=None) -> dict:
    meta = {}
    if tipo_decisao:
        meta["tipo_decisao"] = tipo_decisao
    if citacoes_sem_respaldo:
        meta["citacoes_sem_respaldo"] = citacoes_sem_respaldo
    r = _registrar(app=APP, acao=acao, tipo=tipo_entrada, numero=numero, meta=meta)
    # compatibilidade com a assinatura antiga usada nos testes
    r["tipo_entrada"] = r.pop("tipo")
    return r
