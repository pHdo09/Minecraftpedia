"""Buscas do Trabalho 3 de BD I (Grupo C - Minecraft), agora em MongoDB.

BUSCAS          as 3 buscas pedidas no Trabalho 3 (documento "Buscas para o Trabalho 03 - 2025").
CONSULTAS_APP   outras consultas que a Minecraftpédia faz (junções, agregações, UNION, FK composta).
Cada uma tem a versão SQL (PostgreSQL) e a versão MongoDB (aggregate).
Rodar contra o Atlas:
    export MONGODB_URI="mongodb+srv://..."
    python consultas/buscas.py            # executa as 3 buscas do Trabalho 3
    python consultas/buscas.py --todas    # também as consultas da aplicação
    python consultas/buscas.py --js       # gera consultas/buscas.mongodb.js (para colar no mongosh/Compass)
"""
import json
import os
import re
import sys

_JUNTA_CLASSES = {"$reduce": {"input": "$it.classes", "initialValue": "",
                              "in": {"$cond": [{"$eq": ["$$value", ""]}, "$$this",
                                               {"$concat": ["$$value", ", ", "$$this"]}]}}}

BUSCAS = [
    {
        "titulo": "T3.1 Nome e nível dos jogadores que coletaram mais de 2 itens",
        "tecnica": "JOIN + GROUP BY + HAVING COUNT > 2 -> $size do array embutido coletas com $expr (sem junção)",
        "sql": """SELECT j.nickname, j.experiencia AS nivel, COUNT(c.item) AS itens_coletados,
       SUM(c.quantidade) AS quantidade_total
FROM jogador j
JOIN coleta c ON c.jogador = j.nickname
GROUP BY j.nickname, j.experiencia
HAVING COUNT(c.item) > 2
ORDER BY itens_coletados DESC, j.nickname""",
        "colecao": "jogadores",
        "pipeline": [
            {"$match": {"$expr": {"$gt": [{"$size": "$coletas"}, 2]}}},
            {"$project": {"_id": 0, "nickname": 1, "nivel": "$experiencia",
                          "itens_coletados": {"$size": "$coletas"},
                          "quantidade_total": {"$sum": "$coletas.quantidade"}}},
            {"$sort": {"itens_coletados": -1, "nickname": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "T3.2 Jogadores que colocaram mais de 2 blocos distintos",
        "tecnica": "JOIN + GROUP BY + HAVING COUNT(DISTINCT) -> $setUnion (distintos) + $size + $match",
        "sql": """SELECT j.nickname, COUNT(DISTINCT b.bloco) AS blocos_diferentes
FROM jogador j
JOIN jogador_coloca_bloco b ON b.jogador = j.nickname
GROUP BY j.nickname
HAVING COUNT(DISTINCT b.bloco) > 2
ORDER BY blocos_diferentes DESC, j.nickname""",
        "colecao": "jogadores",
        "pipeline": [
            {"$project": {"_id": 0, "nickname": 1,
                          "blocos_diferentes": {"$size": {"$setUnion": ["$blocos_colocados.bloco"]}}}},
            {"$match": {"blocos_diferentes": {"$gt": 2}}},
            {"$sort": {"blocos_diferentes": -1, "nickname": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "T3.3 Mobs que dropam itens usados no craft de outros itens",
        "tecnica": "5 JOINs + GROUP BY + COUNT(DISTINCT) -> $unwind dos drops + $lookup com pipeline em receitas "
                   "($unwind dos ingredientes + $group) + $lookup em itens",
        "sql": """SELECT m.nome AS mob, m.classe_mob AS tipo_mob, d.item,
       STRING_AGG(DISTINCT ic.classe_item, ', ') AS tipo_item,
       COUNT(DISTINCT r.item_resultado) AS itens_craftaveis
FROM tipo_mob m
JOIN mob_dropa_item d    ON d.mob = m.nome
JOIN crafting_item ci    ON ci.item = d.item AND NOT ci.combustivel
JOIN receita_crafting r  ON r.receita = ci.receita AND r.item_resultado <> d.item
LEFT JOIN item_classe ic ON ic.nome = d.item
GROUP BY m.nome, m.classe_mob, d.item
ORDER BY m.nome, d.item""",
        "colecao": "mobs",
        "pipeline": [
            {"$unwind": "$drops"},
            {"$lookup": {"from": "receitas", "let": {"item": "$drops.item"}, "pipeline": [
                {"$unwind": "$ingredientes"},
                {"$match": {"$expr": {"$and": [{"$eq": ["$ingredientes.item", "$$item"]},
                                               {"$eq": ["$ingredientes.combustivel", False]},
                                               {"$ne": ["$item_resultado", "$$item"]}]}}},
                {"$group": {"_id": "$item_resultado"}},
            ], "as": "craftaveis"}},
            {"$match": {"$expr": {"$gt": [{"$size": "$craftaveis"}, 0]}}},
            {"$lookup": {"from": "itens", "localField": "drops.item", "foreignField": "nome", "as": "it"}},
            {"$unwind": "$it"},
            {"$project": {"_id": 0, "mob": "$nome", "tipo_mob": "$classe_mob", "item": "$drops.item",
                          "tipo_item": _JUNTA_CLASSES, "itens_craftaveis": {"$size": "$craftaveis"}}},
            {"$sort": {"mob": 1, "item": 1}},
        ],
        "ordenada": True,
    },
]

CONSULTAS_APP = [
    {
        "titulo": "A1. Ficha de um mob com a sua especialização (Lobo)",
        "tecnica": "3 LEFT JOIN com as tabelas de especialização -> 1 find, os subtipos já estão no documento",
        "sql": """SELECT m.nome, m.classe_mob, m.vida, m.dano_base,
       h.e_boss, p.montavel, COALESCE(p.domesticavel, n.domesticavel) AS domesticavel, n.sofreu_ataque
FROM tipo_mob m
LEFT JOIN tipo_mob_hostil h   ON h.nome = m.nome
LEFT JOIN tipo_mob_pacifico p ON p.nome = m.nome
LEFT JOIN tipo_mob_neutro n   ON n.nome = m.nome
WHERE m.nome = 'Lobo'""",
        "colecao": "mobs",
        "pipeline": [
            {"$match": {"nome": "Lobo"}},
            {"$project": {"_id": 0, "nome": 1, "classe_mob": 1, "vida": 1, "dano_base": 1,
                          "e_boss": {"$ifNull": ["$hostil.e_boss", None]},
                          "montavel": {"$ifNull": ["$pacifico.montavel", None]},
                          "domesticavel": {"$ifNull": ["$pacifico.domesticavel", "$neutro.domesticavel", None]},
                          "sofreu_ataque": {"$ifNull": ["$neutro.sofreu_ataque", None]}}},
        ],
    },
    {
        "titulo": "A2. Biomas onde a Aranha nasce, com a dimensão de cada bioma",
        "tecnica": "JOIN geração x bioma -> $unwind do array embutido + $lookup",
        "sql": """SELECT g.bioma, b.dimensao, b.temperatura, g.taxa_de_spawn
FROM geracao_mob_bioma g
JOIN tipo_bioma b ON b.nome = g.bioma
WHERE g.mob = 'Aranha'
ORDER BY g.taxa_de_spawn DESC, g.bioma""",
        "colecao": "mobs",
        "pipeline": [
            {"$match": {"nome": "Aranha"}},
            {"$unwind": "$spawn_biomas"},
            {"$lookup": {"from": "biomas", "localField": "spawn_biomas.bioma", "foreignField": "nome", "as": "b"}},
            {"$unwind": "$b"},
            {"$project": {"_id": 0, "bioma": "$spawn_biomas.bioma", "dimensao": "$b.dimensao",
                          "temperatura": "$b.temperatura", "taxa_de_spawn": "$spawn_biomas.taxa_de_spawn"}},
            {"$sort": {"taxa_de_spawn": -1, "bioma": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A3. Quem domesticou ovelhas, quando e em qual mundo",
        "tecnica": "JOIN + LEFT JOIN -> $unwind das domesticações embutidas no jogador + $lookup em mundos",
        "sql": """SELECT d.data_domesticacao, d.name_tag, d.jogador, mu.nome AS nome_mundo
FROM domesticacao_mob d
JOIN jogador j      ON j.nickname = d.jogador
LEFT JOIN mundo mu  ON mu.jogador = j.nickname
WHERE d.mob = 'Ovelha'
ORDER BY d.data_domesticacao""",
        "colecao": "jogadores",
        "pipeline": [
            {"$match": {"domesticacoes.mob": "Ovelha"}},
            {"$unwind": "$domesticacoes"},
            {"$match": {"domesticacoes.mob": "Ovelha"}},
            {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
            {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
            {"$project": {"_id": 0, "data_domesticacao": "$domesticacoes.data_domesticacao",
                          "name_tag": "$domesticacoes.name_tag", "jogador": "$nickname",
                          "nome_mundo": {"$ifNull": ["$mu.nome", None]}}},
            {"$sort": {"data_domesticacao": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A4. Ficha de um jogador: efeito ativo, inventário e mundo (Notch03)",
        "tecnica": "5 JOINs, um deles por FK composta (efeito, nível) -> $lookup com let/pipeline e $expr",
        "sql": """SELECT j.nickname, j.experiencia, e.nome AS efeito, e.tipo_de_efeito, inv.numero_de_slots,
       ij.slot_hotbar_selecionado, mu.nome AS nome_mundo, d.nome AS dimensao
FROM jogador j
LEFT JOIN efeito e ON e.nome = j.efeito AND e.nivel = j.nivel
JOIN inventario inv ON inv.id_inventario = j.inventario
LEFT JOIN inventario_jogador ij ON ij.id_inventario = j.inventario
LEFT JOIN mundo mu ON mu.jogador = j.nickname
LEFT JOIN dimensao d ON d.mundo = mu.save
WHERE j.nickname = 'Notch03'""",
        "colecao": "jogadores",
        "pipeline": [
            {"$match": {"nickname": "Notch03"}},
            {"$lookup": {"from": "efeitos", "let": {"n": "$efeito.nome", "l": "$efeito.nivel"},
                         "pipeline": [{"$match": {"$expr": {"$and": [{"$eq": ["$nome", "$$n"]},
                                                                     {"$eq": ["$nivel", "$$l"]}]}}}],
                         "as": "ef"}},
            {"$lookup": {"from": "inventarios", "localField": "inventario", "foreignField": "id_inventario",
                         "as": "inv"}},
            {"$unwind": "$inv"},
            {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
            {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
            {"$project": {"_id": 0, "nickname": 1, "experiencia": 1,
                          "efeito": {"$ifNull": [{"$first": "$ef.nome"}, None]},
                          "tipo_de_efeito": {"$ifNull": [{"$first": "$ef.tipo_de_efeito"}, None]},
                          "numero_de_slots": "$inv.numero_de_slots",
                          "slot_hotbar_selecionado": {"$ifNull": ["$inv.jogador.slot_hotbar_selecionado", None]},
                          "nome_mundo": {"$ifNull": ["$mu.nome", None]},
                          "dimensao": {"$ifNull": [{"$first": "$mu.dimensoes.nome"}, None]}}},
        ],
    },
    {
        "titulo": "A5. Itens com categoria e classes",
        "tecnica": "3 LEFT JOIN + GROUP BY + STRING_AGG -> campos embutidos + $cond + $reduce (sem junção)",
        "sql": """SELECT i.nome, i.raridade,
       CASE WHEN c.nome IS NOT NULL THEN 'Consumível'
            WHEN d.nome IS NOT NULL THEN 'Desgastável' ELSE 'Item comum' END AS categoria,
       COALESCE(STRING_AGG(DISTINCT ic.classe_item, ', '), '—') AS classes
FROM tipo_item i
LEFT JOIN tipo_item_consumivel c  ON c.nome = i.nome
LEFT JOIN tipo_item_desgastavel d ON d.nome = i.nome
LEFT JOIN item_classe ic          ON ic.nome = i.nome
GROUP BY i.nome, i.raridade, c.nome, d.nome
ORDER BY i.nome""",
        "colecao": "itens",
        "pipeline": [
            {"$project": {"_id": 0, "nome": 1, "raridade": 1,
                          "categoria": {"$cond": [{"$ifNull": ["$consumivel", False]}, "Consumível",
                                                  {"$cond": [{"$ifNull": ["$desgastavel", False]}, "Desgastável",
                                                             "Item comum"]}]},
                          "classes": {"$cond": [{"$eq": [{"$size": "$classes"}, 0]}, "—",
                                                {"$reduce": {"input": "$classes", "initialValue": "",
                                                             "in": {"$cond": [{"$eq": ["$$value", ""]}, "$$this",
                                                                              {"$concat": ["$$value", ", ", "$$this"]}]}}}]}}},
            {"$sort": {"nome": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A6. Receitas com o número de ingredientes (sem contar o combustível)",
        "tecnica": "LEFT JOIN + GROUP BY + COUNT(...) FILTER -> $size de $filter sobre o array embutido",
        "sql": """SELECT r.receita, r.item_resultado, r.tipo_de_crafting,
       COUNT(ci.item) FILTER (WHERE NOT ci.combustivel) AS ingredientes
FROM receita_crafting r
LEFT JOIN crafting_item ci ON ci.receita = r.receita
GROUP BY r.receita, r.item_resultado, r.tipo_de_crafting
ORDER BY r.tipo_de_crafting, r.receita""",
        "colecao": "receitas",
        "pipeline": [
            {"$project": {"_id": 0, "receita": 1, "item_resultado": 1, "tipo_de_crafting": 1,
                          "ingredientes": {"$size": {"$filter": {"input": "$ingredientes",
                                                                 "cond": {"$eq": ["$$this.combustivel", False]}}}}}},
            {"$sort": {"tipo_de_crafting": 1, "receita": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A7. Ingredientes da receita do Alto-forno, com a raridade de cada item",
        "tecnica": "JOIN crafting_item x tipo_item -> $unwind dos ingredientes embutidos + $lookup em itens",
        "sql": """SELECT ci.posicao_slot, ci.item, ti.raridade, ci.quantidade, ci.combustivel
FROM crafting_item ci
JOIN tipo_item ti ON ti.nome = ci.item
WHERE ci.receita = 'Receita_Alto_Forno'
ORDER BY ci.combustivel, ci.posicao_slot""",
        "colecao": "receitas",
        "pipeline": [
            {"$match": {"receita": "Receita_Alto_Forno"}},
            {"$unwind": "$ingredientes"},
            {"$lookup": {"from": "itens", "localField": "ingredientes.item", "foreignField": "nome", "as": "ti"}},
            {"$unwind": "$ti"},
            {"$project": {"_id": 0, "posicao_slot": "$ingredientes.posicao_slot", "item": "$ingredientes.item",
                          "raridade": "$ti.raridade", "quantidade": "$ingredientes.quantidade",
                          "combustivel": "$ingredientes.combustivel"}},
            {"$sort": {"combustivel": 1, "posicao_slot": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A8. Mob que mais aparece (taxa de spawn em biomas + dimensões)",
        "tecnica": "subconsulta com UNION ALL + GROUP BY + ORDER BY/LIMIT -> $sum dos dois arrays do próprio documento",
        "sql": """SELECT g.mob, SUM(g.taxa) AS total
FROM (SELECT mob, taxa_de_spawn AS taxa FROM geracao_mob_bioma
      UNION ALL
      SELECT mob, taxa_de_spawn FROM geracao_mob_dimensao) g
GROUP BY g.mob
ORDER BY total DESC
LIMIT 3""",
        "colecao": "mobs",
        "pipeline": [
            {"$project": {"_id": 0, "mob": "$nome",
                          "total": {"$add": [{"$sum": "$spawn_biomas.taxa_de_spawn"},
                                             {"$sum": "$spawn_dimensoes.taxa_de_spawn"}]}}},
            {"$match": {"total": {"$gt": 0}}},
            {"$sort": {"total": -1, "mob": 1}},
            {"$limit": 3},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A9. Taxa de spawn total por bioma",
        "tecnica": "GROUP BY + SUM -> $unwind + $group",
        "sql": """SELECT bioma, SUM(taxa_de_spawn) AS spawn_total
FROM geracao_mob_bioma
GROUP BY bioma
ORDER BY spawn_total DESC, bioma""",
        "colecao": "mobs",
        "pipeline": [
            {"$unwind": "$spawn_biomas"},
            {"$group": {"_id": "$spawn_biomas.bioma", "spawn_total": {"$sum": "$spawn_biomas.taxa_de_spawn"}}},
            {"$project": {"_id": 0, "bioma": "$_id", "spawn_total": 1}},
            {"$sort": {"spawn_total": -1, "bioma": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A10. Vida média por classe de mob",
        "tecnica": "GROUP BY + AVG + ROUND -> $group com $avg + $round",
        "sql": """SELECT classe_mob, ROUND(AVG(vida), 1)::float AS vida_media
FROM tipo_mob
GROUP BY classe_mob
ORDER BY classe_mob""",
        "colecao": "mobs",
        "pipeline": [
            {"$group": {"_id": "$classe_mob", "vida_media": {"$avg": "$vida"}}},
            {"$project": {"_id": 0, "classe_mob": "$_id", "vida_media": {"$round": ["$vida_media", 1]}}},
            {"$sort": {"classe_mob": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A11. Mobs domesticados por jogador (incluindo quem não domesticou nenhum)",
        "tecnica": "LEFT JOIN + COUNT -> $size do array embutido (quem não tem fica com 0 naturalmente)",
        "sql": """SELECT j.nickname, COUNT(d.mob) AS mobs_domesticados
FROM jogador j
LEFT JOIN domesticacao_mob d ON d.jogador = j.nickname
GROUP BY j.nickname
ORDER BY mobs_domesticados DESC, j.nickname""",
        "colecao": "jogadores",
        "pipeline": [
            {"$project": {"_id": 0, "nickname": 1, "mobs_domesticados": {"$size": "$domesticacoes"}}},
            {"$sort": {"mobs_domesticados": -1, "nickname": 1}},
        ],
        "ordenada": True,
    },
    {
        "titulo": "A12. Busca global: artigos cujo nome contém \"pedra\"",
        "tecnica": "UNION ALL de 8 tabelas + ILIKE -> $unionWith de 8 coleções + $regex",
        "sql": """SELECT * FROM (
  SELECT 'mob' AS tipo, nome, classe_mob AS detalhe FROM tipo_mob
  UNION ALL SELECT 'item', nome, raridade FROM tipo_item
  UNION ALL SELECT 'bloco', nome, CASE WHEN quebravel THEN 'Quebrável' ELSE 'Inquebrável' END FROM tipo_bloco
  UNION ALL SELECT 'bioma', nome, dimensao FROM tipo_bioma
  UNION ALL SELECT 'dimensao', d.nome, mu.nome FROM dimensao d JOIN mundo mu ON mu.save = d.mundo
  UNION ALL SELECT 'jogador', j.nickname, COALESCE(mu.nome, 'Jogador')
            FROM jogador j LEFT JOIN mundo mu ON mu.jogador = j.nickname
  UNION ALL SELECT 'efeito', nome, tipo_de_efeito FROM efeito
  UNION ALL SELECT 'receita', receita, tipo_de_crafting FROM receita_crafting
) t
WHERE nome ILIKE '%pedra%'""",
        "colecao": "mobs",
        "pipeline": [
            {"$project": {"_id": 0, "tipo": {"$literal": "mob"}, "nome": "$nome", "detalhe": "$classe_mob"}},
            {"$unionWith": {"coll": "itens", "pipeline": [
                {"$project": {"_id": 0, "tipo": {"$literal": "item"}, "nome": "$nome", "detalhe": "$raridade"}}]}},
            {"$unionWith": {"coll": "blocos", "pipeline": [
                {"$project": {"_id": 0, "tipo": {"$literal": "bloco"}, "nome": "$nome",
                              "detalhe": {"$cond": ["$quebravel", "Quebrável", "Inquebrável"]}}}]}},
            {"$unionWith": {"coll": "biomas", "pipeline": [
                {"$project": {"_id": 0, "tipo": {"$literal": "bioma"}, "nome": "$nome", "detalhe": "$dimensao"}}]}},
            {"$unionWith": {"coll": "mundos", "pipeline": [
                {"$unwind": "$dimensoes"},
                {"$project": {"_id": 0, "tipo": {"$literal": "dimensao"}, "nome": "$dimensoes.nome",
                              "detalhe": "$nome"}}]}},
            {"$unionWith": {"coll": "jogadores", "pipeline": [
                {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
                {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
                {"$project": {"_id": 0, "tipo": {"$literal": "jogador"}, "nome": "$nickname",
                              "detalhe": {"$ifNull": ["$mu.nome", "Jogador"]}}}]}},
            {"$unionWith": {"coll": "efeitos", "pipeline": [
                {"$project": {"_id": 0, "tipo": {"$literal": "efeito"}, "nome": "$nome",
                              "detalhe": "$tipo_de_efeito"}}]}},
            {"$unionWith": {"coll": "receitas", "pipeline": [
                {"$project": {"_id": 0, "tipo": {"$literal": "receita"}, "nome": "$receita",
                              "detalhe": "$tipo_de_crafting"}}]}},
            {"$match": {"nome": {"$regex": "pedra", "$options": "i"}}},
        ],
    },
]


def _campos_explicitos(pipeline):
    """No $project, troca `campo: 1` por `campo: "$campo"`. O MongoDB devolve os campos incluídos com 1 na
    ordem do documento e os calculados depois; com tudo calculado, a saída segue a ordem das colunas do SELECT."""
    for etapa in pipeline:
        if "$project" in etapa:
            etapa["$project"] = {k: (f"${k}" if v in (1, True) and k != "_id" else v)
                                 for k, v in etapa["$project"].items()}
    return pipeline


for _b in BUSCAS + CONSULTAS_APP:
    _campos_explicitos(_b["pipeline"])


# ──────────────── Exportar como JavaScript (mongosh) ────────────────
_IDENT = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")


def _js(v, nivel=0, largura=96):
    """Formata como JavaScript legível: objetos pequenos numa linha só, chaves sem aspas."""
    def compacto(x):
        if isinstance(x, dict):
            return "{ " + ", ".join(f"{k if _IDENT.match(k) else json.dumps(k)}: {compacto(y)}"
                                    for k, y in x.items()) + " }" if x else "{}"
        if isinstance(x, list):
            return "[" + ", ".join(compacto(y) for y in x) + "]"
        return json.dumps(x, ensure_ascii=False)

    c = compacto(v)
    if len(c) + 2 * nivel <= largura or not isinstance(v, (dict, list)) or not v:
        return c
    pad, pad2 = "  " * nivel, "  " * (nivel + 1)
    if isinstance(v, dict):
        itens = [f"{pad2}{k if _IDENT.match(k) else json.dumps(k)}: {_js(y, nivel + 1, largura)}" for k, y in v.items()]
        return "{\n" + ",\n".join(itens) + f"\n{pad}}}"
    itens = [pad2 + _js(y, nivel + 1, largura) for y in v]
    return "[\n" + ",\n".join(itens) + f"\n{pad}]"


def para_js(busca):
    return f'db.{busca["colecao"]}.aggregate({_js(busca["pipeline"])})'


def gerar_js(caminho):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("// Buscas do Trabalho 3 de BD I em MongoDB (gerado por consultas/buscas.py)\n")
        f.write("// Uso: mongosh \"$MONGODB_URI/minecraftpedia\" consultas/buscas.mongodb.js\n\n")
        for b in BUSCAS + CONSULTAS_APP:
            f.write(f"// {b['titulo']}\n// {b['tecnica']}\n")
            f.write("printjson(" + para_js(b) + ".toArray());\n\n")
    print(f"Gerado {caminho}")


def main():
    if "--js" in sys.argv:
        return gerar_js(os.path.join(os.path.dirname(__file__), "buscas.mongodb.js"))
    from pymongo import MongoClient

    db = MongoClient(os.environ["MONGODB_URI"])[os.environ.get("MONGODB_DB", "minecraftpedia")]
    for b in BUSCAS + (CONSULTAS_APP if "--todas" in sys.argv else []):
        print(f"\n=== {b['titulo']} ===")
        for doc in db[b["colecao"]].aggregate(b["pipeline"]):
            print(" ", doc)


if __name__ == "__main__":
    main()
