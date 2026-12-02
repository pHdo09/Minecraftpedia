"""Migra o banco de BD I (PostgreSQL/Neon) para o MongoDB (Atlas).

Passos:  extrair (PostgreSQL) -> transformar (migracao/transformar.py) -> carregar (MongoDB)

Na transformação entram também os atributos/relacionamentos do MER original de BD I que a
Minecraftpédia não tinha (lidos de sql/bd1_original/POPULATE_MINECRAFT.sql) e as relações acrescentadas
para as buscas do Trabalho 3 (sql/complemento_trabalho3.sql). Ver migracao/bd1_original.py.

Uso:
    # 1) migração direta: lê o PostgreSQL antigo e grava no MongoDB
    export DATABASE_URL="postgresql://...?sslmode=require"      # banco antigo (Neon)
    export MONGODB_URI="mongodb+srv://usuario:senha@cluster.xxxxx.mongodb.net/"
    python migrar.py

    # 2) sem o PostgreSQL: carrega os documentos já convertidos que estão em dados/*.json
    python migrar.py --de-json

    # 3) só gera/atualiza dados/*.json a partir do PostgreSQL (não toca no MongoDB)
    python migrar.py --so-json

Variáveis opcionais: MONGODB_DB (padrão: minecraftpedia).
O script apaga e recria as 10 coleções, com validação ($jsonSchema) e índices.
"""
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

from migracao import bd1_original
from migracao.transformar import ESQUEMAS, INDICES, construir_colecoes

PASTA_JSON = Path(__file__).parent / "dados"


# ──────────────── Extrair ────────────────
def extrair_postgres(dsn):
    import psycopg2
    import psycopg2.extras

    conn = psycopg2.connect(dsn)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'")
            tabelas = [r["table_name"] for r in cur.fetchall()]
            dados = {}
            for t in tabelas:
                cur.execute(f'SELECT * FROM "{t}"')
                dados[t] = [dict(r) for r in cur.fetchall()]
        return dados
    finally:
        conn.close()


# ──────────────── JSON (Extended JSON do MongoDB, compatível com mongoimport --jsonArray) ────────────────
def _para_ejson(v):
    if isinstance(v, datetime):
        return {"$date": v.strftime("%Y-%m-%dT%H:%M:%SZ")}
    if isinstance(v, date):
        return {"$date": f"{v.isoformat()}T00:00:00Z"}
    if isinstance(v, dict):
        return {k: _para_ejson(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_para_ejson(x) for x in v]
    return v


def salvar_json(colecoes):
    PASTA_JSON.mkdir(exist_ok=True)
    for nome, docs in colecoes.items():
        with open(PASTA_JSON / f"{nome}.json", "w", encoding="utf-8") as f:
            json.dump(_para_ejson(docs), f, ensure_ascii=False, indent=2)
    print(f"JSON salvo em {PASTA_JSON}/")


def ler_json():
    from bson import json_util

    return {p.stem: json_util.loads(p.read_text(encoding="utf-8")) for p in sorted(PASTA_JSON.glob("*.json"))}


# ──────────────── Carregar ────────────────
def carregar_mongo(uri, nome_db, colecoes):
    from pymongo import ASCENDING, MongoClient

    cliente = MongoClient(uri, serverSelectionTimeoutMS=20000)
    db = cliente[nome_db]
    for nome, docs in colecoes.items():
        db.drop_collection(nome)
        db.create_collection(nome, validator={"$jsonSchema": ESQUEMAS[nome]}, validationLevel="strict")
        for campos, unico in INDICES.get(nome, []):
            db[nome].create_index([(c, ASCENDING) for c in campos], unique=unico)
        if docs:
            db[nome].insert_many(docs)
        print(f"  {nome:<22} {db[nome].count_documents({}):>3} documentos")
    cliente.close()


def main():
    args = set(sys.argv[1:])
    if "--de-json" in args:
        colecoes = ler_json()
    else:
        dsn = os.environ.get("DATABASE_URL")
        if not dsn:
            sys.exit("Defina DATABASE_URL (PostgreSQL antigo) ou use --de-json.")
        print("1. Extraindo tabelas do PostgreSQL...")
        tabelas = extrair_postgres(dsn)
        print(f"   {len(tabelas)} tabelas, {sum(map(len, tabelas.values()))} linhas")
        print("2. Transformando em documentos (+ atributos do MER original de BD I)...")
        colecoes = construir_colecoes(tabelas, bd1_original.ler(), bd1_original.ler_complemento())
        salvar_json(colecoes)
        if "--so-json" in args:
            return
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        sys.exit("Defina MONGODB_URI (connection string do MongoDB Atlas).")
    print("3. Carregando no MongoDB...")
    carregar_mongo(uri, os.environ.get("MONGODB_DB", "minecraftpedia"), colecoes)
    print("\nMigração concluída!")


if __name__ == "__main__":
    main()
