"""Auditoria do Leia por Mim — wrapper sobre colosso_core.auditoria.

A tabela é compartilhada (`eventos`, campo app="leia-por-mim"); este módulo
só traduz a assinatura histórica do projeto para a do núcleo e expõe os
direitos do titular (LGPD, art. 18) com o app já fixado.
"""
from colosso_core import auditoria as _core
from colosso_core.auditoria import hash_numero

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
    r = _core.registrar(app=APP, acao=acao, tipo=tipo_entrada, numero=numero,
                        meta=meta, conexao=conexao)
    # compatibilidade com a assinatura antiga usada nos testes
    r["tipo_entrada"] = r.pop("tipo")
    return r


# --- Direitos do titular (comandos MEUS DADOS / APAGAR) e consentimento ---

def consentir(numero: str, conexao=None) -> bool:
    return _core.consentir(APP, numero, conexao)


def tem_consentimento(numero: str, conexao=None) -> bool:
    """Fail-closed: sem banco, False — carta do INSS (dado sensível) não processa."""
    return _core.tem_consentimento(APP, numero, conexao)


def consultar_dados(numero: str, conexao=None) -> list[dict]:
    return _core.consultar_titular(APP, numero, conexao)


def apagar_dados(numero: str, conexao=None) -> int:
    return _core.apagar_titular(APP, numero, conexao)
