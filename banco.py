"""Consultas da Minecraftpédia no MongoDB.

Cada função recebe o objeto `db` (pymongo.database.Database) e devolve dicionários/listas com
os mesmos campos que as consultas SQL da versão PostgreSQL devolviam. Assim o app (app.py)
continua montando os artigos do mesmo jeito; só a origem dos dados mudou.
"""
from datetime import datetime

SEM_ID = {"_id": 0}


def _limpa(v):
    """datetime (BSON Date) -> date, para exibir igual ao DATE do PostgreSQL."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, dict):
        return {k: _limpa(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_limpa(x) for x in v]
    return v


def _ordena(docs, campos):
    """Põe os campos na ordem em que foram pedidos no $project/projeção.
    O MongoDB devolve primeiro os campos incluídos com 1 (na ordem do documento) e depois os calculados;
    aqui a ordem fica igual à das colunas do SELECT original, que é a ordem mostrada nas tabelas."""
    campos = [c for c in campos if c != "_id"]
    return [{**{c: d[c] for c in campos if c in d}, **{k: v for k, v in d.items() if k not in campos}} for d in docs]


def _agg(colecao, pipeline):
    docs = list(colecao.aggregate(pipeline))
    projecoes = [p["$project"] for p in pipeline if "$project" in p]
    if projecoes:
        docs = _ordena(docs, list(projecoes[-1]))
    return _limpa(docs)


def _find(colecao, filtro, projecao, ordem=None):
    cur = colecao.find(filtro, {**SEM_ID, **projecao})
    if ordem:
        cur = cur.sort(ordem)
    return _limpa(_ordena(list(cur), list(projecao)))


def _null(expr):
    """Garante o campo com valor null quando não existe (como o LEFT JOIN do SQL)."""
    return {"$ifNull": [expr, None]}


# $lookup por chave composta (efeito = nome + nível), como a FK composta do modelo relacional
LOOKUP_EFEITO = {"$lookup": {
    "from": "efeitos", "let": {"n": "$efeito.nome", "l": "$efeito.nivel"},
    "pipeline": [{"$match": {"$expr": {"$and": [{"$eq": ["$nome", "$$n"]}, {"$eq": ["$nivel", "$$l"]}]}}}],
    "as": "ef"}}


# ═════════════════════════ Mobs ═════════════════════════
def mob(db, nome):
    m = db.mobs.find_one({"nome": nome}, {**SEM_ID, "spawn_biomas": 0, "spawn_dimensoes": 0, "drops": 0})
    if not m:
        return None
    h, p, n = m.pop("hostil", None) or {}, m.pop("pacifico", None) or {}, m.pop("neutro", None) or {}
    ef = m.pop("efeito", None) or {}
    return {**m, "efeito": ef.get("nome"), "nivel": ef.get("nivel"),
            "sensibilidade_ao_sol": h.get("sensibilidade_ao_sol"), "spawn_no_escuro": h.get("spawn_no_escuro"),
            "barra_de_vida_visivel": h.get("barra_de_vida_visivel"), "e_boss": h.get("e_boss"),
            "comportamento_de_fuga": p.get("comportamento_de_fuga"), "montavel": p.get("montavel"),
            "domesticavel": p.get("domesticavel", n.get("domesticavel")), "sofreu_ataque": n.get("sofreu_ataque")}


def mob_drops(db, nome):
    """Relação Tipo Mob -dropa- Tipo Item (acrescentada para as buscas do Trabalho 3)."""
    return _agg(db.mobs, [
        {"$match": {"nome": nome}},
        {"$unwind": "$drops"},
        {"$lookup": {"from": "itens", "localField": "drops.item", "foreignField": "nome", "as": "it"}},
        {"$unwind": "$it"},
        {"$project": {"_id": 0, "item": "$drops.item", "raridade": "$it.raridade",
                      "quantidade_maxima": "$drops.quantidade_maxima"}},
        {"$sort": {"item": 1}},
    ])


def mob_biomas(db, nome):
    return _agg(db.mobs, [
        {"$match": {"nome": nome}},
        {"$unwind": "$spawn_biomas"},
        {"$lookup": {"from": "biomas", "localField": "spawn_biomas.bioma", "foreignField": "nome", "as": "b"}},
        {"$unwind": "$b"},
        {"$project": {"_id": 0, "bioma": "$spawn_biomas.bioma", "dimensao": "$b.dimensao",
                      "temperatura": "$b.temperatura", "taxa_de_spawn": "$spawn_biomas.taxa_de_spawn"}},
        {"$sort": {"taxa_de_spawn": -1, "bioma": 1}},
    ])


def mob_dimensoes(db, nome):
    return _agg(db.mobs, [
        {"$match": {"nome": nome}},
        {"$unwind": "$spawn_dimensoes"},
        {"$lookup": {"from": "mundos", "localField": "spawn_dimensoes.dimensao", "foreignField": "dimensoes.nome",
                     "as": "mu"}},
        {"$unwind": "$mu"},
        {"$project": {"_id": 0, "dimensao": "$spawn_dimensoes.dimensao", "nome_mundo": "$mu.nome",
                      "taxa_de_spawn": "$spawn_dimensoes.taxa_de_spawn"}},
        {"$sort": {"taxa_de_spawn": -1}},
    ])


def mob_domesticacoes(db, nome):
    return _agg(db.jogadores, [
        {"$match": {"domesticacoes.mob": nome}},
        {"$unwind": "$domesticacoes"},
        {"$match": {"domesticacoes.mob": nome}},
        {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
        {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 0, "data_domesticacao": "$domesticacoes.data_domesticacao",
                      "name_tag": _null("$domesticacoes.name_tag"), "coordenadas": "$domesticacoes.coordenadas",
                      "jogador": "$nickname", "nome_mundo": _null("$mu.nome")}},
        {"$sort": {"data_domesticacao": 1}},
    ])


# ═════════════════════════ Itens ═════════════════════════
def item(db, nome):
    r = _agg(db.itens, [
        {"$match": {"nome": nome}},
        LOOKUP_EFEITO,
        {"$project": {
            "_id": 0, "nome": 1, "dano_base": 1, "area_de_ataque": 1, "repulsao": 1, "pilha_maxima": 1,
            "raridade": 1, "classes": 1,
            "efeito_nome": _null("$efeito.nome"), "nivel": _null("$efeito.nivel"),
            "tipo_de_efeito": _null({"$first": "$ef.tipo_de_efeito"}),
            "tempo_de_efeito": _null({"$first": "$ef.tempo_de_efeito"}),
            "lancavel": _null("$consumivel.lancavel"), "fome_recuperada": _null("$consumivel.fome_recuperada"),
            "durabilidade": _null("$desgastavel.durabilidade"), "equipavel": _null("$desgastavel.equipavel"),
            "encantamento": _null("$desgastavel.encantamento"),
            "categoria": {"$cond": [{"$ifNull": ["$consumivel", False]}, "Consumível",
                                    {"$cond": [{"$ifNull": ["$desgastavel", False]}, "Desgastável", "Item comum"]}]},
        }},
    ])
    return r[0] if r else None


def item_dropado_por(db, nome):
    return _agg(db.mobs, [
        {"$match": {"drops.item": nome}},
        {"$unwind": "$drops"},
        {"$match": {"drops.item": nome}},
        {"$project": {"_id": 0, "mob": "$nome", "classe_mob": 1, "quantidade_maxima": "$drops.quantidade_maxima"}},
        {"$sort": {"mob": 1}},
    ])


def item_coletado_por(db, nome):
    return _agg(db.jogadores, [
        {"$match": {"coletas.item": nome}},
        {"$unwind": "$coletas"},
        {"$match": {"coletas.item": nome}},
        {"$project": {"_id": 0, "jogador": "$nickname", "quantidade": "$coletas.quantidade"}},
        {"$sort": {"quantidade": -1, "jogador": 1}},
    ])


def item_feito_por(db, nome):
    return _find(db.receitas, {"item_resultado": nome},
                 {"receita": 1, "tipo_de_crafting": 1, "quantidade_resultado": 1, "tempo_para_o_crafting": 1},
                 [("receita", 1)])


def item_usado_em(db, nome):
    return _agg(db.receitas, [
        {"$match": {"ingredientes.item": nome}},
        {"$unwind": "$ingredientes"},
        {"$match": {"ingredientes.item": nome}},
        {"$project": {"_id": 0, "receita": 1, "item_resultado": 1, "tipo_de_crafting": 1,
                      "quantidade": "$ingredientes.quantidade", "combustivel": "$ingredientes.combustivel"}},
        {"$sort": {"receita": 1}},
    ])


def item_slots(db, nome):
    return _agg(db.inventarios, [
        {"$match": {"slots.item": nome}},
        {"$unwind": "$slots"},
        {"$match": {"slots.item": nome}},
        {"$lookup": {"from": "jogadores", "localField": "id_inventario", "foreignField": "inventario", "as": "j"}},
        {"$unwind": {"path": "$j", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 0, "inventario": "$id_inventario", "classe_inventario": 1,
                      "numero_slot": "$slots.numero_slot", "quantidade": "$slots.quantidade",
                      "jogador": _null("$j.nickname")}},
        {"$sort": {"inventario": 1}},
    ])


def item_drops(db, nome):
    return _agg(db.entidades_dinamicas, [
        {"$match": {"item": nome}},
        {"$project": {"_id": 0, "entidade": "$nome", "data_de_criacao": 1, "quebravel": 1, "hitbox": 1}},
        {"$sort": {"data_de_criacao": 1}},
    ])


# ═════════════════════════ Blocos ═════════════════════════
def bloco(db, nome):
    b = db.blocos.find_one({"nome": nome}, SEM_ID)
    if not b:
        return None
    ref = b.pop("slot_referencia")
    return {**b, "numero_slot": ref["numero_slot"], "inventario": ref["inventario"]}


def bloco_colocado_por(db, nome):
    return _agg(db.jogadores, [
        {"$match": {"blocos_colocados.bloco": nome}},
        {"$unwind": "$blocos_colocados"},
        {"$match": {"blocos_colocados.bloco": nome}},
        {"$project": {"_id": 0, "jogador": "$nickname", "quantidade": "$blocos_colocados.quantidade"}},
        {"$sort": {"quantidade": -1, "jogador": 1}},
    ])


def bloco_geracao(db, nome):
    return _agg(db.biomas, [
        {"$match": {"blocos_gerados.bloco": nome}},
        {"$unwind": "$blocos_gerados"},
        {"$match": {"blocos_gerados.bloco": nome}},
        {"$project": {"_id": 0, "bioma": "$nome", "dimensao": 1, "temperatura": 1,
                      "taxa_de_geracao": "$blocos_gerados.taxa_de_geracao"}},
        {"$sort": {"taxa_de_geracao": -1, "bioma": 1}},
    ])


def bloco_slot(db, inventario, numero_slot):
    return _agg(db.inventarios, [
        {"$match": {"id_inventario": inventario}},
        {"$unwind": "$slots"},
        {"$match": {"slots.numero_slot": numero_slot}},
        {"$project": {"_id": 0, "inventario": "$id_inventario", "classe_inventario": 1,
                      "numero_slot": "$slots.numero_slot", "item": "$slots.item", "quantidade": "$slots.quantidade"}},
    ])


# ═════════════════════════ Biomas ═════════════════════════
def bioma(db, nome):
    r = _agg(db.biomas, [
        {"$match": {"nome": nome}},
        {"$lookup": {"from": "mundos", "localField": "dimensao", "foreignField": "dimensoes.nome", "as": "mu"}},
        {"$unwind": "$mu"},
        {"$set": {"d": {"$first": {"$filter": {"input": "$mu.dimensoes", "cond": {"$eq": ["$$this.nome", "$dimensao"]}}}}}},
        {"$project": {"_id": 0, "nome": 1, "altitude_media": 1, "temperatura": 1, "tipo_de_precipitacao": 1,
                      "cor_da_folhagem": 1, "cor_da_agua": 1, "dimensao": 1, "estruturas": 1,
                      "aparencia_visual": "$d.aparencia_visual", "pode_dormir": "$d.pode_dormir",
                      "nome_mundo": "$mu.nome", "dificuldade": "$mu.dificuldade", "jogador": "$mu.jogador"}},
    ])
    if not r:
        return None
    b = r[0]
    b["estruturas"] = [{"estrutura": e["nome"], "variante": e["variante"], "extensao": e["extensao"]}
                       for e in b["estruturas"]]
    return b


def bioma_mobs(db, nome):
    return _agg(db.mobs, [
        {"$match": {"spawn_biomas.bioma": nome}},
        {"$unwind": "$spawn_biomas"},
        {"$match": {"spawn_biomas.bioma": nome}},
        {"$project": {"_id": 0, "mob": "$nome", "classe_mob": 1, "vida": 1,
                      "taxa_de_spawn": "$spawn_biomas.taxa_de_spawn"}},
        {"$sort": {"taxa_de_spawn": -1, "mob": 1}},
    ])


def bioma_blocos(db, nome):
    return _agg(db.biomas, [
        {"$match": {"nome": nome}},
        {"$unwind": "$blocos_gerados"},
        {"$lookup": {"from": "blocos", "localField": "blocos_gerados.bloco", "foreignField": "nome", "as": "t"}},
        {"$unwind": "$t"},
        {"$project": {"_id": 0, "bloco": "$blocos_gerados.bloco", "durabilidade": "$t.durabilidade",
                      "taxa_de_geracao": "$blocos_gerados.taxa_de_geracao"}},
        {"$sort": {"taxa_de_geracao": -1, "bloco": 1}},
    ])


# ═════════════════════════ Mundos e dimensões ═════════════════════════
def dimensao(db, nome):
    r = _agg(db.mundos, [
        {"$match": {"dimensoes.nome": nome}},
        {"$unwind": "$dimensoes"},
        {"$match": {"dimensoes.nome": nome}},
        {"$project": {"_id": 0, "nome": "$dimensoes.nome", "aparencia_visual": "$dimensoes.aparencia_visual",
                      "pode_dormir": "$dimensoes.pode_dormir", "portais": "$dimensoes.portais", "mundo": "$save",
                      "seed": 1, "nome_mundo": "$nome", "dificuldade": 1, "modo": 1, "tipo_mundo": "$tipo",
                      "permitir_comandos": 1, "gerar_estruturas": 1, "jogador": 1}},
    ])
    return r[0] if r else None


def dimensao_mobs(db, nome):
    return _agg(db.mobs, [
        {"$match": {"spawn_dimensoes.dimensao": nome}},
        {"$unwind": "$spawn_dimensoes"},
        {"$match": {"spawn_dimensoes.dimensao": nome}},
        {"$project": {"_id": 0, "mob": "$nome", "classe_mob": 1, "taxa_de_spawn": "$spawn_dimensoes.taxa_de_spawn"}},
        {"$sort": {"taxa_de_spawn": -1}},
    ])


def dimensao_biomas(db, nome):
    return _agg(db.biomas, [
        {"$match": {"dimensao": nome}},
        {"$project": {"_id": 0, "bioma": "$nome", "temperatura": 1, "altitude_media": 1}},
        {"$sort": {"bioma": 1}},
    ])


def dimensao_baus(db, nome):
    return _agg(db.inventarios, [
        {"$match": {"bau.dimensao": nome}},
        {"$project": {"_id": 0, "id_inventario": 1, "classe_inventario": 1, "numero_de_slots": 1,
                      "expansivel": "$bau.expansivel", "coordenadas_bau": "$bau.coordenadas_bau"}},
        {"$sort": {"id_inventario": 1}},
    ])


# ═════════════════════════ Jogadores ═════════════════════════
def jogador(db, nickname):
    r = _agg(db.jogadores, [
        {"$match": {"nickname": nickname}},
        LOOKUP_EFEITO,
        {"$lookup": {"from": "inventarios", "localField": "inventario", "foreignField": "id_inventario", "as": "inv"}},
        {"$unwind": "$inv"},
        {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
        {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
        {"$project": {
            "_id": 0, "nickname": 1, "vida": 1, "dano_base": 1, "fome": 1, "experiencia": 1, "folego": 1,
            "armadura": 1, "hitbox": 1, "velocidade": 1, "pulo": 1, "inventario": 1,
            "efeito": _null("$efeito.nome"), "nivel": _null("$efeito.nivel"),
            "tipo_de_efeito": _null({"$first": "$ef.tipo_de_efeito"}),
            "tempo_de_efeito": _null({"$first": "$ef.tempo_de_efeito"}),
            "numero_de_slots": "$inv.numero_de_slots",
            "slot_hotbar_selecionado": _null("$inv.jogador.slot_hotbar_selecionado"),
            "nome_mundo": _null("$mu.nome"), "modo": _null("$mu.modo"), "dificuldade": _null("$mu.dificuldade"),
            "dimensao": _null({"$first": "$mu.dimensoes.nome"})}},
    ])
    return r[0] if r else None


def jogador_itens(db, id_inventario):
    return _agg(db.inventarios, [
        {"$match": {"id_inventario": id_inventario}},
        {"$unwind": "$slots"},
        {"$lookup": {"from": "itens", "localField": "slots.item", "foreignField": "nome", "as": "ti"}},
        {"$unwind": "$ti"},
        {"$project": {"_id": 0, "numero_slot": "$slots.numero_slot", "item": "$slots.item",
                      "raridade": "$ti.raridade", "quantidade": "$slots.quantidade"}},
        {"$sort": {"numero_slot": 1}},
    ])


def jogador_coletas(db, nickname):
    return _agg(db.jogadores, [
        {"$match": {"nickname": nickname}},
        {"$unwind": "$coletas"},
        {"$lookup": {"from": "itens", "localField": "coletas.item", "foreignField": "nome", "as": "it"}},
        {"$unwind": "$it"},
        {"$project": {"_id": 0, "item": "$coletas.item", "raridade": "$it.raridade",
                      "quantidade": "$coletas.quantidade"}},
        {"$sort": {"quantidade": -1, "item": 1}},
    ])


def jogador_blocos(db, nickname):
    return _agg(db.jogadores, [
        {"$match": {"nickname": nickname}},
        {"$unwind": "$blocos_colocados"},
        {"$project": {"_id": 0, "bloco": "$blocos_colocados.bloco", "quantidade": "$blocos_colocados.quantidade"}},
        {"$sort": {"quantidade": -1, "bloco": 1}},
    ])


def jogador_mobs(db, nickname):
    return _agg(db.jogadores, [
        {"$match": {"nickname": nickname}},
        {"$unwind": "$domesticacoes"},
        {"$lookup": {"from": "mobs", "localField": "domesticacoes.mob", "foreignField": "nome", "as": "m"}},
        {"$unwind": "$m"},
        {"$project": {"_id": 0, "mob": "$domesticacoes.mob", "classe_mob": "$m.classe_mob",
                      "name_tag": _null("$domesticacoes.name_tag"),
                      "data_domesticacao": "$domesticacoes.data_domesticacao",
                      "coordenadas": "$domesticacoes.coordenadas"}},
        {"$sort": {"data_domesticacao": 1}},
    ])


# ═════════════════════════ Efeitos ═════════════════════════
def efeito(db, nome):
    return db.efeitos.find_one({"nome": nome}, SEM_ID)


def efeito_jogadores(db, nome):
    return _agg(db.jogadores, [
        {"$match": {"efeito.nome": nome}},
        {"$project": {"_id": 0, "jogador": "$nickname", "vida": 1, "experiencia": 1}},
    ])


def efeito_mobs(db, nome):
    """Relação "Afeta" (Efeito x Tipo Mob) do MER original."""
    return _agg(db.mobs, [
        {"$match": {"efeito.nome": nome}},
        {"$project": {"_id": 0, "mob": "$nome", "classe_mob": 1}},
        {"$sort": {"mob": 1}},
    ])


def efeito_itens(db, nome):
    return _agg(db.itens, [
        {"$match": {"efeito.nome": nome}},
        {"$project": {"_id": 0, "item": "$nome", "raridade": 1}},
    ])


# ═════════════════════════ Receitas ═════════════════════════
def receita(db, nome):
    return db.receitas.find_one({"receita": nome}, {**SEM_ID, "ingredientes": 0})


def receita_ingredientes(db, nome):
    return _agg(db.receitas, [
        {"$match": {"receita": nome}},
        {"$unwind": "$ingredientes"},
        {"$lookup": {"from": "itens", "localField": "ingredientes.item", "foreignField": "nome", "as": "ti"}},
        {"$unwind": "$ti"},
        {"$project": {"_id": 0, "posicao_slot": "$ingredientes.posicao_slot", "item": "$ingredientes.item",
                      "raridade": "$ti.raridade", "quantidade": "$ingredientes.quantidade",
                      "combustivel": "$ingredientes.combustivel"}},
        {"$sort": {"combustivel": 1, "posicao_slot": 1}},
    ])


def receita_outras(db, item_resultado, nome):
    return _find(db.receitas, {"item_resultado": item_resultado, "receita": {"$ne": nome}},
                 {"receita": 1, "tipo_de_crafting": 1, "tempo_para_o_crafting": 1}, [("receita", 1)])


# ═════════════════════════ Índices (listas de cada seção) ═════════════════════════
def indice_mobs(db):
    return _agg(db.mobs, [
        {"$project": {"_id": 0, "nome": 1, "classe_mob": 1, "vida": 1, "dano_base": 1, "velocidade": 1,
                      "biomas": {"$size": "$spawn_biomas"}}},
        {"$sort": {"classe_mob": 1, "nome": 1}},
    ])


def indice_itens(db):
    return _agg(db.itens, [
        {"$project": {
            "_id": 0, "nome": 1, "raridade": 1,
            "categoria": {"$cond": [{"$ifNull": ["$consumivel", False]}, "Consumível",
                                    {"$cond": [{"$ifNull": ["$desgastavel", False]}, "Desgastável", "Item comum"]}]},
            "classes": {"$cond": [{"$eq": [{"$size": "$classes"}, 0]}, "—",
                                  {"$reduce": {"input": "$classes", "initialValue": "",
                                               "in": {"$cond": [{"$eq": ["$$value", ""]}, "$$this",
                                                                {"$concat": ["$$value", ", ", "$$this"]}]}}}]}}},
        {"$sort": {"nome": 1}},
    ])


def indice_blocos(db):
    return _agg(db.blocos, [
        {"$lookup": {"from": "biomas", "localField": "nome", "foreignField": "blocos_gerados.bloco", "as": "g"}},
        {"$project": {"_id": 0, "nome": 1, "durabilidade": 1, "condicao_de_quebra": 1, "quebravel": 1,
                      "dropavel": 1, "biomas": {"$size": "$g"}}},
        {"$sort": {"nome": 1}},
    ])


def indice_biomas(db):
    return _agg(db.biomas, [
        {"$lookup": {"from": "mundos", "localField": "dimensao", "foreignField": "dimensoes.nome", "as": "mu"}},
        {"$unwind": "$mu"},
        {"$project": {"_id": 0, "nome": 1, "temperatura": 1, "altitude_media": 1, "tipo_de_precipitacao": 1,
                      "dimensao": 1, "nome_mundo": "$mu.nome"}},
        {"$sort": {"nome": 1}},
    ])


def indice_dimensoes(db):
    return _agg(db.mundos, [
        {"$unwind": "$dimensoes"},
        {"$project": {"_id": 0, "nome": "$dimensoes.nome", "nome_mundo": "$nome", "jogador": 1, "modo": 1,
                      "dificuldade": 1, "pode_dormir": "$dimensoes.pode_dormir"}},
        {"$sort": {"nome": 1}},
    ])


def indice_jogadores(db):
    return _agg(db.jogadores, [
        {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
        {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 0, "nickname": 1, "vida": 1, "experiencia": 1, "armadura": 1,
                      "nome_mundo": _null("$mu.nome"), "modo": _null("$mu.modo")}},
        {"$sort": {"experiencia": -1}},
    ])


def indice_efeitos(db):
    return _find(db.efeitos, {}, {"nome": 1, "nivel": 1, "tipo_de_efeito": 1, "tempo_de_efeito": 1}, [("nivel", 1)])


def indice_receitas(db):
    return _agg(db.receitas, [
        {"$project": {"_id": 0, "receita": 1, "item_resultado": 1, "tipo_de_crafting": 1, "tempo_para_o_crafting": 1,
                      "ingredientes": {"$size": {"$filter": {"input": "$ingredientes",
                                                             "cond": {"$eq": ["$$this.combustivel", False]}}}}}},
        {"$sort": {"tipo_de_crafting": 1, "receita": 1}},
    ])


def indice_estruturas(db):
    return _agg(db.biomas, [
        {"$unwind": "$estruturas"},
        {"$project": {"_id": 0, "estrutura": "$estruturas.nome", "variante": "$estruturas.variante",
                      "extensao": "$estruturas.extensao", "bioma": "$nome", "dimensao": 1, "temperatura": 1}},
        {"$sort": {"estrutura": 1, "variante": 1}},
    ])


# ═════════════════════════ Estruturas ═════════════════════════
def estrutura(db, nome):
    """Todas as variantes de uma estrutura (PK de TIPO_ESTRUTURA = nome + variante), com bioma e mundo."""
    return _agg(db.biomas, [
        {"$match": {"estruturas.nome": nome}},
        {"$unwind": "$estruturas"},
        {"$match": {"estruturas.nome": nome}},
        {"$lookup": {"from": "mundos", "localField": "dimensao", "foreignField": "dimensoes.nome", "as": "mu"}},
        {"$unwind": "$mu"},
        {"$project": {"_id": 0, "variante": "$estruturas.variante", "extensao": "$estruturas.extensao",
                      "bioma": "$nome", "dimensao": 1, "temperatura": 1, "altitude_media": 1,
                      "nome_mundo": "$mu.nome"}},
        {"$sort": {"variante": 1}},
    ])


# ═════════════════════════ Busca global (UNION ALL -> $unionWith) ═════════════════════════
def nomes(db):
    def p(tipo, nome, detalhe):
        return {"$project": {"_id": 0, "tipo": {"$literal": tipo}, "nome": nome, "detalhe": detalhe}}

    return _agg(db.mobs, [
        p("mob", "$nome", "$classe_mob"),
        {"$unionWith": {"coll": "itens", "pipeline": [p("item", "$nome", "$raridade")]}},
        {"$unionWith": {"coll": "blocos", "pipeline": [
            p("bloco", "$nome", {"$cond": ["$quebravel", "Quebrável", "Inquebrável"]})]}},
        {"$unionWith": {"coll": "biomas", "pipeline": [p("bioma", "$nome", "$dimensao")]}},
        {"$unionWith": {"coll": "mundos", "pipeline": [{"$unwind": "$dimensoes"},
                                                       p("dimensao", "$dimensoes.nome", "$nome")]}},
        {"$unionWith": {"coll": "jogadores", "pipeline": [
            {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
            {"$unwind": {"path": "$mu", "preserveNullAndEmptyArrays": True}},
            p("jogador", "$nickname", {"$ifNull": ["$mu.nome", "Jogador"]})]}},
        {"$unionWith": {"coll": "efeitos", "pipeline": [p("efeito", "$nome", "$tipo_de_efeito")]}},
        {"$unionWith": {"coll": "receitas", "pipeline": [p("receita", "$receita", "$tipo_de_crafting")]}},
        {"$unionWith": {"coll": "biomas", "pipeline": [
            {"$unwind": "$estruturas"},
            {"$group": {"_id": "$estruturas.nome", "biomas": {"$addToSet": "$nome"}}},
            p("estrutura", "$_id", {"$reduce": {
                "input": {"$sortArray": {"input": "$biomas", "sortBy": 1}}, "initialValue": "",
                "in": {"$cond": [{"$eq": ["$$value", ""]}, "$$this", {"$concat": ["$$value", ", ", "$$this"]}]}}})]}},
    ])


# ═════════════════════════ Página inicial ═════════════════════════
def contagens(db):
    return {"mobs": db.mobs.count_documents({}), "itens": db.itens.count_documents({}),
            "blocos": db.blocos.count_documents({}), "biomas": db.biomas.count_documents({}),
            "mundos": db.mundos.count_documents({}), "jogadores": db.jogadores.count_documents({}),
            "receitas": db.receitas.count_documents({})}


def curiosidades(db):
    """As quatro consultas do quadro "Você sabia?"."""
    def primeiro(r):
        return r[0] if r else None

    f1 = primeiro(_agg(db.mobs, [
        {"$project": {"_id": 0, "mob": "$nome", "total": {"$add": [{"$sum": "$spawn_biomas.taxa_de_spawn"},
                                                                   {"$sum": "$spawn_dimensoes.taxa_de_spawn"}]}}},
        {"$match": {"total": {"$gt": 0}}},
        {"$sort": {"total": -1, "mob": 1}}, {"$limit": 1}]))
    f2 = primeiro(_agg(db.jogadores, [
        {"$lookup": {"from": "mundos", "localField": "nickname", "foreignField": "jogador", "as": "mu"}},
        {"$unwind": "$mu"},
        {"$sort": {"experiencia": -1}}, {"$limit": 1},
        {"$project": {"_id": 0, "nickname": 1, "experiencia": 1, "nome_mundo": "$mu.nome"}}]))
    f3 = primeiro(_agg(db.jogadores, [
        {"$project": {"_id": 0, "jogador": "$nickname", "n": {"$size": "$domesticacoes"}}},
        {"$match": {"n": {"$gt": 0}}},
        {"$sort": {"n": -1, "jogador": 1}}, {"$limit": 1}]))
    f4 = primeiro(_find(db.biomas, {}, {"nome": 1, "temperatura": 1, "dimensao": 1}, [("temperatura", -1)])[:1])
    return f1, f2, f3, f4


# ═════════════════════════ Estatísticas ═════════════════════════
def est_spawn_por_bioma(db):
    return _agg(db.mobs, [
        {"$unwind": "$spawn_biomas"},
        {"$group": {"_id": "$spawn_biomas.bioma", "spawn_total": {"$sum": "$spawn_biomas.taxa_de_spawn"}}},
        {"$project": {"_id": 0, "bioma": "$_id", "spawn_total": 1}},
        {"$sort": {"spawn_total": -1, "bioma": 1}},
    ])


def est_experiencia(db):
    return _find(db.jogadores, {}, {"nickname": 1, "experiencia": 1}, [("experiencia", -1)])


def est_vida_media(db):
    return _agg(db.mobs, [
        {"$group": {"_id": "$classe_mob", "vida_media": {"$avg": "$vida"}}},
        {"$project": {"_id": 0, "classe_mob": "$_id", "vida_media": {"$round": ["$vida_media", 1]}}},
        {"$sort": {"classe_mob": 1}},
    ])


def est_domesticados(db):
    return _agg(db.jogadores, [
        {"$project": {"_id": 0, "nickname": 1, "mobs_domesticados": {"$size": "$domesticacoes"}}},
        {"$sort": {"mobs_domesticados": -1, "nickname": 1}},
    ])


def est_temperatura(db):
    return _find(db.biomas, {}, {"nome": 1, "temperatura": 1}, [("temperatura", 1)])


def est_receitas_por_estacao(db):
    return _agg(db.receitas, [
        {"$group": {"_id": "$tipo_de_crafting", "receitas": {"$sum": 1}}},
        {"$project": {"_id": 0, "tipo_de_crafting": "$_id", "receitas": 1}},
        {"$sort": {"receitas": -1, "tipo_de_crafting": 1}},
    ])


def est_mundos_por_dificuldade(db):
    return _agg(db.mundos, [
        {"$group": {"_id": "$dificuldade", "mundos": {"$sum": 1}}},
        {"$project": {"_id": 0, "dificuldade": "$_id", "mundos": 1}},
        {"$sort": {"mundos": -1, "dificuldade": 1}},
    ])
