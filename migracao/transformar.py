"""Transforma as 27 tabelas relacionais (BD I) nas 10 coleções do MongoDB.

Entrada: dicionário {nome_da_tabela: [linhas como dicionários]}, com os nomes de
tabelas e colunas já em minúsculas e sem acento (como no PostgreSQL do Neon).
Saída:   dicionário {nome_da_colecao: [documentos]}.

Este módulo não depende de banco nenhum: só reorganiza os dados. Por isso ele é usado
tanto na migração a partir do PostgreSQL quanto nos testes.

Regras usadas (o relatório explica cada uma):
* Especializações (TIPO_MOB_HOSTIL/PACÍFICO/NEUTRO, TIPO_ITEM_CONSUMÍVEL/DESGASTÁVEL,
  INVENTÁRIO_JOGADOR/BAÚ) viram subdocumentos dentro do documento da entidade genérica.
* Atributo multivalorado (ITEM_CLASSE) vira array de strings.
* Entidades fracas e relações 1:N "possuídas" por um dono viram arrays embutidos:
  CRAFTING_ITEM -> receitas.ingredientes, SLOT_INVENTÁRIO -> inventarios.slots,
  DIMENSÃO e DIMENSÃO_PORTAL -> mundos.dimensoes[].portais, TIPO_ESTRUTURA -> biomas.estruturas,
  DOMESTICAÇÃO_MOB -> jogadores.domesticacoes.
* Relações N:M com atributo (GERAÇÃO_*) viram arrays no lado mais consultado:
  GERAÇÃO_MOB_BIOMA e GERAÇÃO_MOB_DIMENSÃO -> mobs.spawn_biomas / mobs.spawn_dimensoes,
  GERAÇÃO_BLOCO_BIOMA -> biomas.blocos_gerados.
* Chaves estrangeiras compostas (efeito + nível, slot + inventário) viram subdocumentos de referência.

Complemento do MER original (BD I): a Minecraftpédia ampliou o banco de BD I e, no caminho, deixou
de fora alguns atributos/relacionamentos do MER. Quando `orig` (as linhas do POPULATE original, ver
migracao/bd1_original.py) é passado, eles voltam:
* "Afeta" (Efeito x Tipo Mob)     -> mobs.efeito {nome, nivel}
* Encantamento (desgastável)      -> itens.desgastavel.encantamento
* os 10 itens originais de BD I (poções/alimentos ligados a efeitos) entram no catálogo
* atributo Dimensão do baú ("Overworld") -> inventarios.bau.tipo_dimensao

Complemento das buscas do Trabalho 3 (`comp`, de sql/complemento_trabalho3.sql):
* "Coleta" (Jogador x Tipo Item, N:M, com quantidade) -> jogadores.coletas [{item, quantidade}]
* Jogador coloca Tipo Bloco (com quantidade)           -> jogadores.blocos_colocados [{bloco, quantidade}]
* Tipo Mob dropa Tipo Item (com quantidade máxima)     -> mobs.drops [{item, quantidade_maxima}]
"""
from collections import defaultdict
from datetime import date, datetime


def _data(v):
    """DATE do PostgreSQL -> datetime (o BSON só tem o tipo Date com hora)."""
    if v is None or isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    return datetime.fromisoformat(str(v))


def _agrupa(linhas, chave):
    g = defaultdict(list)
    for r in linhas:
        g[r[chave]].append(r)
    return g


def _ref_efeito(nome, nivel):
    return {"nome": nome, "nivel": nivel} if nome is not None else None


def _mescla_bd1(t, orig):
    """Acrescenta às tabelas da Minecraftpédia o que só existe no banco original de BD I."""
    t = {k: [dict(r) for r in v] for k, v in t.items()}
    nomes_itens = {i["nome"] for i in t["tipo_item"]}
    novos = [i for i in orig["tipo_item"] if i["nome"] not in nomes_itens]
    t["tipo_item"] += [{"nome": i["nome"], "dano_base": i["dano_base"], "area_de_ataque": i["area_de_ataque"],
                        "repulsao": i["repulsao"], "pilha_maxima": i["pilha_maxima"], "raridade": i["raridade"],
                        "efeito_nome": i["efeito_nome"], "nivel": i["nivel"]} for i in novos]
    nn = {i["nome"] for i in novos}
    t["item_classe"] += [r for r in orig["item_classe"] if r["nome"] in nn]
    t["tipo_item_consumivel"] += [r for r in orig["tipo_item_consumivel"] if r["nome"] in nn]
    t["tipo_item_desgastavel"] += [r for r in orig["tipo_item_desgastavel"] if r["nome"] in nn]
    t["_encantamento"] = {r["nome"]: r.get("encantamento") for r in orig["tipo_item_desgastavel"]}
    t["_efeito_mob"] = {m["nome"]: (m["efeito"], m["nivel"]) for m in orig["tipo_mob"]}
    t["_tipo_dimensao_bau"] = {b["tipo_bau"]: b["dimensao"] for b in orig["inventario_bau"]}
    return t


def construir_colecoes(t, orig=None, comp=None):
    """t: {tabela: [linhas]} da Minecraftpédia; orig: linhas do BD I original; comp: complemento do T3
    -> {colecao: [documentos]}"""
    if orig:
        t = _mescla_bd1(t, orig)
    comp = comp or {}
    coletas = _agrupa(comp.get("coleta", []), "jogador")
    colocados = _agrupa(comp.get("jogador_coloca_bloco", []), "jogador")
    drops = _agrupa(comp.get("mob_dropa_item", []), "mob")
    encant = t.get("_encantamento", {})
    efeito_mob, tipo_dim = t.get("_efeito_mob", {}), t.get("_tipo_dimensao_bau", {})
    # ── efeitos ─────────────────────────────────────────────
    efeitos = [{"nome": e["nome"], "nivel": e["nivel"], "tempo_de_efeito": e["tempo_de_efeito"],
                "tipo_de_efeito": e["tipo_de_efeito"]}
               for e in sorted(t["efeito"], key=lambda e: e["nivel"])]

    # ── itens (+ consumível, desgastável, classes) ──────────
    consum = {r["nome"]: r for r in t["tipo_item_consumivel"]}
    desg = {r["nome"]: r for r in t["tipo_item_desgastavel"]}
    classes = _agrupa(t["item_classe"], "nome")
    itens = []
    for i in t["tipo_item"]:
        doc = {"nome": i["nome"], "dano_base": i["dano_base"], "area_de_ataque": i["area_de_ataque"],
               "repulsao": i["repulsao"], "pilha_maxima": i["pilha_maxima"], "raridade": i["raridade"],
               "efeito": _ref_efeito(i["efeito_nome"], i["nivel"]),
               "classes": sorted(c["classe_item"] for c in classes.get(i["nome"], []))}
        if i["nome"] in consum:
            c = consum[i["nome"]]
            doc["consumivel"] = {"lancavel": c["lancavel"], "fome_recuperada": c["fome_recuperada"]}
        if i["nome"] in desg:
            d = desg[i["nome"]]
            doc["desgastavel"] = {"durabilidade": d["durabilidade"], "equipavel": d["equipavel"],
                                  "encantamento": d.get("encantamento", encant.get(i["nome"]))}
        itens.append(doc)

    # ── receitas (+ crafting_item) ──────────────────────────
    ingr = _agrupa(t["crafting_item"], "receita")
    receitas = []
    for r in t["receita_crafting"]:
        receitas.append({
            "receita": r["receita"], "tipo_de_crafting": r["tipo_de_crafting"],
            "tempo_para_o_crafting": r["tempo_para_o_crafting"],
            "item_resultado": r["item_resultado"], "quantidade_resultado": r["quantidade_resultado"],
            "ingredientes": [{"posicao_slot": c["posicao_slot"], "item": c["item"], "quantidade": c["quantidade"],
                              "combustivel": c["combustivel"]}
                             for c in sorted(ingr.get(r["receita"], []),
                                             key=lambda c: (c["combustivel"], c["posicao_slot"]))],
        })

    # ── mobs (+ hostil/pacífico/neutro, spawns) ─────────────
    hostil = {r["nome"]: r for r in t["tipo_mob_hostil"]}
    pacif = {r["nome"]: r for r in t["tipo_mob_pacifico"]}
    neutro = {r["nome"]: r for r in t["tipo_mob_neutro"]}
    sp_bioma = _agrupa(t["geracao_mob_bioma"], "mob")
    sp_dim = _agrupa(t["geracao_mob_dimensao"], "mob")
    mobs = []
    for m in t["tipo_mob"]:
        doc = {k: m[k] for k in ("nome", "vida", "dano_base", "folego", "hitbox", "velocidade", "pulo",
                                 "xp_dropavel", "raio_de_deteccao", "prociavel", "armadura",
                                 "item_carregavel", "classe_mob")}
        n = m["nome"]
        ef = (m.get("efeito"), m.get("nivel")) if m.get("efeito") else efeito_mob.get(n, (None, None))
        doc["efeito"] = _ref_efeito(*ef)
        if n in hostil:
            h = hostil[n]
            doc["hostil"] = {k: h[k] for k in ("sensibilidade_ao_sol", "spawn_no_escuro",
                                               "barra_de_vida_visivel", "e_boss")}
        if n in pacif:
            p = pacif[n]
            doc["pacifico"] = {k: p[k] for k in ("domesticavel", "comportamento_de_fuga", "montavel")}
        if n in neutro:
            x = neutro[n]
            doc["neutro"] = {k: x[k] for k in ("sofreu_ataque", "domesticavel")}
        doc["drops"] = [{"item": d["item"], "quantidade_maxima": d["quantidade_maxima"]}
                        for d in sorted(drops.get(n, []), key=lambda d: d["item"])]
        doc["spawn_biomas"] = [{"bioma": g["bioma"], "taxa_de_spawn": g["taxa_de_spawn"]}
                               for g in sorted(sp_bioma.get(n, []), key=lambda g: -g["taxa_de_spawn"])]
        doc["spawn_dimensoes"] = [{"dimensao": g["dimensao"], "taxa_de_spawn": g["taxa_de_spawn"]}
                                  for g in sorted(sp_dim.get(n, []), key=lambda g: -g["taxa_de_spawn"])]
        mobs.append(doc)

    # ── mundos (+ dimensões + portais) ──────────────────────
    portais = _agrupa(t["dimensao_portal"], "dimensao")
    dims = _agrupa(t["dimensao"], "mundo")
    mundos = []
    for w in t["mundo"]:
        doc = {k: w[k] for k in ("save", "seed", "nome", "dificuldade", "permitir_comandos", "tipo", "modo",
                                 "gerar_bau_bonus", "gerar_estruturas", "experimentos", "pacote_de_dados",
                                 "jogador")}
        doc["dimensoes"] = [{"nome": d["nome"], "aparencia_visual": d["aparencia_visual"],
                             "pode_dormir": d["pode_dormir"],
                             "portais": [{"tipo_do_portal": p["tipo_do_portal"], "coordenadas": p["coordenadas"]}
                                         for p in portais.get(d["nome"], [])]}
                            for d in dims.get(w["save"], [])]
        mundos.append(doc)

    # ── biomas (+ estruturas, blocos gerados) ───────────────
    estr = _agrupa(t["tipo_estrutura"], "bioma")
    gen_bloco = _agrupa(t["geracao_bloco_bioma"], "bioma")
    biomas = []
    for b in t["tipo_bioma"]:
        doc = {k: b[k] for k in ("nome", "altitude_media", "temperatura", "tipo_de_precipitacao",
                                 "cor_da_folhagem", "cor_da_agua", "dimensao")}
        doc["estruturas"] = [{"nome": e["nome"], "variante": e["variante"], "extensao": e["extensao"]}
                             for e in sorted(estr.get(b["nome"], []), key=lambda e: (e["nome"], e["variante"]))]
        doc["blocos_gerados"] = [{"bloco": g["bloco"], "taxa_de_geracao": g["taxa_de_geracao"]}
                                 for g in sorted(gen_bloco.get(b["nome"], []), key=lambda g: -g["taxa_de_geracao"])]
        biomas.append(doc)

    # ── blocos ──────────────────────────────────────────────
    blocos = [{k: b[k] for k in ("nome", "durabilidade", "condicao_de_quebra", "hitbox", "dropavel",
                                 "interagivel", "quebravel", "coletavel")}
              | {"slot_referencia": {"inventario": b["inventario"], "numero_slot": b["numero_slot"]}}
              for b in t["tipo_bloco"]]

    # ── inventários (+ slots, jogador, baú) ─────────────────
    slots = _agrupa(t["slot_inventario"], "inventario")
    inv_jog = {r["id_inventario"]: r for r in t["inventario_jogador"]}
    inv_bau = {r["tipo_bau"]: r for r in t["inventario_bau"]}
    inventarios = []
    for i in sorted(t["inventario"], key=lambda i: i["id_inventario"]):
        n = i["id_inventario"]
        doc = {"id_inventario": n, "numero_de_slots": i["numero_de_slots"],
               "classe_inventario": i["classe_inventario"],
               "slots": [{"numero_slot": s["numero_slot"], "item": s["item"], "quantidade": s["quantidade"],
                          "mostrar_durabilidade_atual": s["mostrar_durabilidade_atual"]}
                         for s in sorted(slots.get(n, []), key=lambda s: s["numero_slot"])]}
        if n in inv_jog:
            doc["jogador"] = {"slot_hotbar_selecionado": inv_jog[n]["slot_hotbar_selecionado"]}
        if n in inv_bau:
            b = inv_bau[n]
            # As colunas Dimensão e Nome do baú guardavam o mesmo valor; ficou só "dimensao".
            doc["bau"] = {"expansivel": b["expansivel"], "coordenadas_bau": b["coordenadas_bau"],
                          "dimensao": b["nome"], "tipo_dimensao": tipo_dim.get(n)}
        inventarios.append(doc)

    # ── jogadores (+ domesticações) ─────────────────────────
    doms = _agrupa(t["domesticacao_mob"], "jogador")
    jogadores = []
    for j in t["jogador"]:
        doc = {k: j[k] for k in ("nickname", "vida", "dano_base", "fome", "experiencia", "folego", "armadura",
                                 "hitbox", "velocidade", "pulo", "inventario")}
        doc["efeito"] = _ref_efeito(j["efeito"], j["nivel"])
        doc["domesticacoes"] = [{"data_domesticacao": _data(d["data_domesticacao"]), "mob": d["mob"],
                                 "name_tag": d["name_tag"], "coordenadas": d["coordenadas"]}
                                for d in sorted(doms.get(j["nickname"], []),
                                                key=lambda d: str(d["data_domesticacao"]))]
        doc["coletas"] = [{"item": c["item"], "quantidade": c["quantidade"]}
                          for c in sorted(coletas.get(j["nickname"], []), key=lambda c: c["item"])]
        doc["blocos_colocados"] = [{"bloco": b["bloco"], "quantidade": b["quantidade"]}
                                   for b in sorted(colocados.get(j["nickname"], []), key=lambda b: b["bloco"])]
        jogadores.append(doc)

    # ── entidades dinâmicas ─────────────────────────────────
    entidades = [{"nome": e["nome"], "data_de_criacao": _data(e["data_de_criacao"]), "quebravel": e["quebravel"],
                  "hitbox": e["hitbox"], "item": e["item"]}
                 for e in sorted(t["entidade_dinamica"], key=lambda e: str(e["data_de_criacao"]))]

    return {"efeitos": efeitos, "itens": itens, "receitas": receitas, "mobs": mobs, "mundos": mundos,
            "biomas": biomas, "blocos": blocos, "inventarios": inventarios, "jogadores": jogadores,
            "entidades_dinamicas": entidades}


# Índices: as chaves primárias viram índices únicos; as FKs mais consultadas ganham índice comum.
INDICES = {
    "efeitos": [(["nome", "nivel"], True), (["nivel"], True)],
    "itens": [(["nome"], True), (["efeito.nome"], False)],
    "receitas": [(["receita"], True), (["item_resultado"], False), (["ingredientes.item"], False)],
    "mobs": [(["nome"], True), (["efeito.nome"], False), (["drops.item"], False), (["spawn_biomas.bioma"], False),
             (["spawn_dimensoes.dimensao"], False)],
    "mundos": [(["save"], True), (["dimensoes.nome"], True), (["jogador"], False)],
    "biomas": [(["nome"], True), (["dimensao"], False), (["blocos_gerados.bloco"], False)],
    "blocos": [(["nome"], True)],
    "inventarios": [(["id_inventario"], True), (["slots.item"], False), (["bau.dimensao"], False)],
    "jogadores": [(["nickname"], True), (["domesticacoes.mob"], False), (["efeito.nome"], False),
                  (["coletas.item"], False), (["blocos_colocados.bloco"], False)],
    "entidades_dinamicas": [(["nome", "data_de_criacao"], True), (["item"], False)],
}


def _s(*tipos):
    return {"bsonType": list(tipos) if len(tipos) > 1 else tipos[0]}


INT, INT_N, STR, STR_N, BOOL, BOOL_N, DATE = (_s("int", "long"), _s("int", "long", "null"), _s("string"),
                                              _s("string", "null"), _s("bool"), _s("bool", "null"), _s("date"))
REF_EFEITO = {"bsonType": ["object", "null"], "required": ["nome", "nivel"],
              "properties": {"nome": STR, "nivel": INT}}


def _obj(props, required=None):
    return {"bsonType": "object", "required": required if required is not None else list(props),
            "properties": props}


def _arr(item):
    return {"bsonType": "array", "items": item}


# Validação ($jsonSchema): faz o papel dos NOT NULL e dos tipos das colunas.
ESQUEMAS = {
    "efeitos": _obj({"nome": STR, "nivel": INT, "tempo_de_efeito": INT, "tipo_de_efeito": STR}),
    "itens": _obj({"nome": STR, "dano_base": INT, "area_de_ataque": INT, "repulsao": INT, "pilha_maxima": INT,
                   "raridade": STR, "efeito": REF_EFEITO, "classes": _arr(STR),
                   "consumivel": _obj({"lancavel": BOOL, "fome_recuperada": INT_N}, ["lancavel"]),
                   "desgastavel": _obj({"durabilidade": INT, "equipavel": BOOL, "encantamento": STR_N},
                                       ["durabilidade", "equipavel"])},
                  ["nome", "dano_base", "area_de_ataque", "repulsao", "pilha_maxima", "raridade", "classes"]),
    "receitas": _obj({"receita": STR, "tipo_de_crafting": STR, "tempo_para_o_crafting": INT_N,
                      "item_resultado": STR_N, "quantidade_resultado": INT,
                      "ingredientes": _arr(_obj({"posicao_slot": INT, "item": STR, "quantidade": INT,
                                                 "combustivel": BOOL}))},
                     ["receita", "tipo_de_crafting", "quantidade_resultado", "ingredientes"]),
    "mobs": _obj({"nome": STR, "vida": INT, "dano_base": INT_N, "folego": INT, "hitbox": INT, "velocidade": INT,
                  "pulo": INT, "xp_dropavel": INT, "raio_de_deteccao": INT, "prociavel": BOOL_N,
                  "armadura": INT_N, "item_carregavel": INT_N, "classe_mob": STR, "efeito": REF_EFEITO,
                  "hostil": _obj({"sensibilidade_ao_sol": BOOL, "spawn_no_escuro": BOOL,
                                  "barra_de_vida_visivel": BOOL, "e_boss": BOOL}),
                  "pacifico": _obj({"domesticavel": BOOL, "comportamento_de_fuga": BOOL, "montavel": BOOL}),
                  "neutro": _obj({"sofreu_ataque": BOOL, "domesticavel": BOOL}),
                  "drops": _arr(_obj({"item": STR, "quantidade_maxima": INT})),
                  "spawn_biomas": _arr(_obj({"bioma": STR, "taxa_de_spawn": INT})),
                  "spawn_dimensoes": _arr(_obj({"dimensao": STR, "taxa_de_spawn": INT}))},
                 ["nome", "vida", "folego", "hitbox", "velocidade", "pulo", "xp_dropavel", "raio_de_deteccao",
                  "classe_mob", "drops", "spawn_biomas", "spawn_dimensoes"]),
    "mundos": _obj({"save": STR, "seed": INT, "nome": STR, "dificuldade": STR, "permitir_comandos": BOOL,
                    "tipo": STR, "modo": STR, "gerar_bau_bonus": BOOL, "gerar_estruturas": BOOL,
                    "experimentos": BOOL, "pacote_de_dados": STR, "jogador": STR,
                    "dimensoes": _arr(_obj({"nome": STR, "aparencia_visual": STR, "pode_dormir": BOOL,
                                            "portais": _arr(_obj({"tipo_do_portal": STR, "coordenadas": INT}))}))}),
    "biomas": _obj({"nome": STR, "altitude_media": INT, "temperatura": INT, "tipo_de_precipitacao": STR_N,
                    "cor_da_folhagem": STR_N, "cor_da_agua": STR_N, "dimensao": STR,
                    "estruturas": _arr(_obj({"nome": STR, "variante": STR, "extensao": INT})),
                    "blocos_gerados": _arr(_obj({"bloco": STR, "taxa_de_geracao": INT}))},
                   ["nome", "altitude_media", "temperatura", "dimensao", "estruturas", "blocos_gerados"]),
    "blocos": _obj({"nome": STR, "durabilidade": INT, "condicao_de_quebra": INT_N, "hitbox": INT, "dropavel": BOOL,
                    "interagivel": BOOL, "quebravel": BOOL, "coletavel": BOOL,
                    "slot_referencia": _obj({"inventario": INT, "numero_slot": INT})},
                   ["nome", "durabilidade", "hitbox", "dropavel", "interagivel", "quebravel", "coletavel",
                    "slot_referencia"]),
    "inventarios": _obj({"id_inventario": INT, "numero_de_slots": INT, "classe_inventario": STR,
                         "slots": _arr(_obj({"numero_slot": INT, "item": STR, "quantidade": INT,
                                             "mostrar_durabilidade_atual": INT})),
                         "jogador": _obj({"slot_hotbar_selecionado": INT}),
                         "bau": _obj({"expansivel": BOOL, "coordenadas_bau": INT, "dimensao": STR,
                                      "tipo_dimensao": STR_N}, ["expansivel", "coordenadas_bau", "dimensao"])},
                        ["id_inventario", "numero_de_slots", "classe_inventario", "slots"]),
    "jogadores": _obj({"nickname": STR, "vida": INT, "dano_base": INT, "fome": INT, "experiencia": INT,
                       "folego": INT, "armadura": INT, "hitbox": INT, "velocidade": INT_N, "pulo": INT,
                       "inventario": INT, "efeito": REF_EFEITO,
                       "domesticacoes": _arr(_obj({"data_domesticacao": DATE, "mob": STR, "name_tag": STR_N,
                                                   "coordenadas": INT}, ["data_domesticacao", "mob", "coordenadas"])),
                       "coletas": _arr(_obj({"item": STR, "quantidade": INT})),
                       "blocos_colocados": _arr(_obj({"bloco": STR, "quantidade": INT}))},
                      ["nickname", "vida", "dano_base", "fome", "experiencia", "folego", "armadura", "hitbox",
                       "pulo", "inventario", "domesticacoes", "coletas", "blocos_colocados"]),
    "entidades_dinamicas": _obj({"nome": STR, "data_de_criacao": DATE, "quebravel": BOOL, "hitbox": INT,
                                 "item": STR}),
}
