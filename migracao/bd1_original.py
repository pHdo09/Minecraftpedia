"""Lê o POPULATE original do Trabalho de BD I (sql/bd1_original/POPULATE_MINECRAFT.sql).

A Minecraftpédia (Parte 1) usa uma versão ampliada do banco de BD I: catálogo de itens maior,
receitas com item resultado e combustível. Nessa ampliação, alguns atributos e relacionamentos do
MER/MREL original ficaram de fora:
  * TIPO_MOB.(Efeito, Nível)          - relacionamento "Afeta" entre Efeito e Tipo Mob
  * TIPO_ITEM.(Quantidade, Nickname)  - relacionamento "Coleta" entre Jogador e Tipo Item
  * TIPO_ITEM_DESGASTÁVEL.Encantamento
  * os 10 itens originais (poções e alimentos ligados a efeitos)
Também lê sql/complemento_trabalho3.sql (relações e dados acrescentados para as buscas do
Trabalho 3). Este módulo devolve as linhas originais para que a migração recoloque esses dados no MongoDB.
Não precisa de banco: faz o parse dos INSERTs.
"""
import re
import unicodedata
from pathlib import Path

_SQL = Path(__file__).resolve().parent.parent / "sql"
ARQUIVO = _SQL / "bd1_original" / "POPULATE_MINECRAFT.sql"
COMPLEMENTO = _SQL / "complemento_trabalho3.sql"   # coletas, blocos colocados e drops (buscas do Trabalho 3)

_TOKEN = re.compile(r"\s*(?:'((?:[^']|'')*)'|(NULL|true|false)|(-?\d+))\s*", re.I)


def _norm(nome):
    nfd = unicodedata.normalize("NFD", nome)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower().strip()


def _tuplas(texto):
    """'(1, 'a', NULL), (2, 'b''c', true)' -> [[1, 'a', None], [2, "b'c", True]]"""
    linhas, i, n = [], 0, len(texto)
    while i < n:
        if texto[i] != "(":
            i += 1
            continue
        i += 1
        vals = []
        while True:
            m = _TOKEN.match(texto, i)
            if not m:
                raise ValueError(f"valor inesperado perto de: {texto[i:i + 40]!r}")
            s, kw, num = m.groups()
            if s is not None:
                vals.append(s.replace("''", "'"))
            elif kw is not None:
                vals.append({"null": None, "true": True, "false": False}[kw.lower()])
            else:
                vals.append(int(num))
            i = m.end()
            if texto[i] == ",":
                i += 1
            elif texto[i] == ")":
                i += 1
                break
        linhas.append(vals)
    return linhas


def ler(arquivo=ARQUIVO):
    """{tabela: [linhas]} com nomes de tabelas/colunas em minúsculas e sem acento."""
    sql = Path(arquivo).read_text(encoding="utf-8")
    tabelas = {}
    for m in re.finditer(r"INSERT\s+INTO\s+(\S+)\s*\(([^)]*)\)\s*VALUES(.*?);", sql, re.S | re.I):
        tabela = _norm(m.group(1))
        colunas = [_norm(c) for c in m.group(2).split(",")]
        tabelas.setdefault(tabela, []).extend(dict(zip(colunas, v)) for v in _tuplas(m.group(3)))
    return tabelas


def ler_complemento():
    """Linhas de sql/complemento_trabalho3.sql: coleta, jogador_coloca_bloco, mob_dropa_item."""
    return ler(COMPLEMENTO)


if __name__ == "__main__":
    for t, linhas in ler().items():
        print(f"{t:<24} {len(linhas)}")
