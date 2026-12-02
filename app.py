"""Minecraftpédia: uma wiki navegável sobre o banco de dados de Minecraft (BD I), agora em MongoDB (BD II)."""
import html
import os
import random
import unicodedata
from functools import partial

import pandas as pd
import streamlit as st
from pymongo import MongoClient
from pymongo.errors import AutoReconnect, PyMongoError, ServerSelectionTimeoutError

import banco

st.set_page_config(page_title="Minecraftpédia", page_icon="⛏️", layout="wide")

# ──────────────────────────── Estilo ────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Silkscreen:wght@400;700&display=swap');
h1 { font-family:'Press Start 2P',monospace !important; font-size:1.45rem !important; line-height:1.6 !important;
     border-bottom:4px solid #4c7a2b; padding-bottom:.7rem !important; }
h2, h3 { font-family:'Silkscreen',monospace !important; border-bottom:2px solid #9aa59a; padding-bottom:.25rem; }
.stButton > button { border-radius:0; border:2px solid #1f2420; background:#f7f8f5; box-shadow:3px 3px 0 #1f2420;
     transition:transform .08s, box-shadow .08s; }
.stButton > button:hover { transform:translate(2px,2px); box-shadow:1px 1px 0 #1f2420; border-color:#1f2420; color:#1f2420; }
.ib { border:3px solid #1f2420; background:#f7f8f5; box-shadow:5px 5px 0 #1f2420; margin-bottom:1.2rem; }
.ib-t { background:#4c7a2b; color:#fff; font-family:'Silkscreen',monospace; font-size:1.2rem; text-align:center; padding:.55rem .4rem; }
.ib-s { background:#7a5233; color:#f7f8f5; text-align:center; padding:.25rem; font-size:.88rem; }
.ib table { width:100%; border-collapse:collapse; margin:0; }
.ib th { text-align:left; font-weight:600; padding:.3rem .6rem; width:46%; border-top:1px solid #c5ccc2; vertical-align:top; }
.ib td { padding:.3rem .6rem; border-top:1px solid #c5ccc2; }
.grade { display:grid; grid-template-columns:repeat(3,92px); gap:0; width:max-content; background:#c6c6c6; padding:6px;
         border:3px solid #1f2420; margin:.4rem 0 1rem; }
.slot { background:#8b8b8b; border:3px solid; border-color:#373737 #fff #fff #373737; height:92px; display:flex;
        flex-direction:column; align-items:center; justify-content:center; font-size:.72rem; text-align:center;
        color:#fff; text-shadow:1px 1px 0 #3f3f3f; line-height:1.15; padding:2px; }
.slot b { font-family:'Silkscreen',monospace; font-size:.9rem; }
.linha { display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin:.4rem 0 1rem; }
.linha .grade { margin:0; }
.coluna { display:flex; flex-direction:column; gap:6px; }
.coluna .grade { margin:0; }
.slot.comb { background:#7a5233; }
.seta { font-family:'Silkscreen',monospace; font-size:1.6rem; }
.lead { font-size:1.08rem; line-height:1.65; max-width:70ch; }
</style>
""",
    unsafe_allow_html=True,
)

# ──────────────────────────── Banco de dados (MongoDB) ────────────────────────────
def _config(chave, padrao=None):
    v = os.environ.get(chave)
    if not v:
        try:
            v = st.secrets[chave]
        except Exception:
            v = padrao
    return v


@st.cache_resource(show_spinner=False)
def _banco():
    """Um cliente MongoDB reaproveitado entre as consultas (o pymongo já mantém um pool de conexões)."""
    cliente = MongoClient(_config("MONGODB_URI"), serverSelectionTimeoutMS=20000, appname="minecraftpedia")
    return cliente[_config("MONGODB_DB", "minecraftpedia")]


@st.cache_data(ttl=300, show_spinner=False)
def q(funcao, *args):
    """Executa uma consulta de banco.py e guarda o resultado por 5 minutos.
    Se a conexão cair, recria o cliente e tenta de novo uma vez."""
    for tentativa in (1, 2):
        try:
            return getattr(banco, funcao)(_banco(), *args)
        except (AutoReconnect, ServerSelectionTimeoutError):
            _banco.clear()
            if tentativa == 2:
                raise


# ──────────────────────────── Utilidades ────────────────────────────
LABELS = {
    "nome": "Nome", "vida": "Vida", "dano_base": "Dano base", "folego": "Fôlego", "velocidade": "Velocidade",
    "classe_mob": "Classe", "taxa_de_spawn": "Taxa de spawn", "taxa_de_geracao": "Taxa de geração",
    "bioma": "Bioma", "dimensao": "Dimensão", "mundo": "Mundo", "jogador": "Jogador", "mob": "Mob",
    "item": "Item", "bloco": "Bloco", "raridade": "Raridade", "quantidade": "Quantidade", "numero_slot": "Slot",
    "inventario": "Inventário", "classe_inventario": "Tipo de inventário", "numero_de_slots": "Slots",
    "expansivel": "Expansível", "coordenadas_bau": "Coordenadas", "coordenadas": "Coordenadas",
    "data_domesticacao": "Data de domesticação", "name_tag": "Name tag", "tipo_do_portal": "Tipo de portal",
    "receita": "Receita", "tipo_de_crafting": "Tipo de crafting", "tempo_para_o_crafting": "Tempo (s)",
    "posicao_slot": "Posição", "estrutura": "Estrutura", "variante": "Variante", "extensao": "Extensão",
    "temperatura": "Temperatura", "altitude_media": "Altitude média", "tipo_de_precipitacao": "Precipitação",
    "durabilidade": "Durabilidade", "condicao_de_quebra": "Condição de quebra", "experiencia": "Experiência",
    "nivel": "Nível", "tipo_de_efeito": "Tipo", "tempo_de_efeito": "Duração", "categoria": "Categoria",
    "classes": "Classes", "dificuldade": "Dificuldade", "modo": "Modo", "nome_mundo": "Mundo",
    "data_de_criacao": "Data de criação", "entidade": "Entidade", "quebravel": "Quebrável", "dropavel": "Dropável",
    "tipo": "Tipo", "detalhe": "Detalhe", "id_inventario": "Inventário", "pode_dormir": "Pode dormir",
    "ingredientes": "Ingredientes", "nickname": "Nickname", "armadura": "Armadura", "biomas": "Biomas",
    "hitbox": "Hitbox", "spawn_total": "Taxa de spawn total", "mobs": "Mobs", "vida_media": "Vida média",
    "mobs_domesticados": "Mobs domesticados", "mundos": "Mundos", "item_resultado": "Produz",
    "quantidade_resultado": "Qtd. produzida", "receitas": "Receitas", "combustivel": "Combustível",
    "quantidade_maxima": "Qtd. máxima", "encantamento": "Encantamento",
}
KIND_LABEL = {"mob": "Mob", "item": "Item", "bloco": "Bloco", "bioma": "Bioma", "dimensao": "Dimensão",
              "jogador": "Jogador", "efeito": "Efeito", "receita": "Receita", "estrutura": "Estrutura"}
SECAO = {"mob": "Mobs", "item": "Itens", "bloco": "Blocos", "bioma": "Biomas", "dimensao": "Mundos e dimensões",
         "jogador": "Jogadores", "efeito": "Efeitos", "receita": "Receitas", "estrutura": "Estruturas"}
SECOES = ["Início", "Mobs", "Itens", "Blocos", "Biomas", "Mundos e dimensões", "Jogadores", "Efeitos",
          "Receitas", "Estruturas", "Estatísticas"]


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn").lower()


def esc(v):
    return html.escape(str(v))


def fmt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, bool):
        return "Sim" if v else "Não"
    return esc(v)


def sim(v):
    return None if v is None else bool(v)


# ──────────────────────────── Navegação ────────────────────────────
def abrir(kind, nome):
    st.session_state.entidade = (kind, nome)
    st.session_state.nav = SECAO[kind]
    st.session_state.busca = ""


def fechar():
    st.session_state.entidade = None


def trocar_secao():
    st.session_state.entidade = None
    st.session_state.busca = ""


def ir(secao):
    st.session_state.nav = secao
    st.session_state.entidade = None
    st.session_state.busca = ""


def _pick(key, targets):
    sel = st.session_state[key].selection.rows
    if sel and targets[sel[0]] and targets[sel[0]][1] is not None:
        abrir(*targets[sel[0]])


def tabela(rows, name_col=None, kind=None, targets=None, key="tab"):
    """Mostra uma tabela. Se houver destino, clicar em uma linha abre o artigo."""
    if not rows:
        st.caption("Nenhum registro relacionado.")
        return
    d = pd.DataFrame(rows)
    if targets is None and kind and name_col:
        targets = [(kind, n if pd.notna(n) else None) for n in d[name_col]]
    d = d.rename(columns=lambda c: LABELS.get(c, c.replace("_", " ").capitalize()))
    if targets:
        st.dataframe(d, hide_index=True, width="stretch", key=key, selection_mode="single-row",
                     on_select=partial(_pick, key, targets))
    else:
        st.dataframe(d, hide_index=True, width="stretch")


def chips(kind, nomes, ctx):
    nomes = [n for n in nomes if n]
    if not nomes:
        return
    cols = st.columns(min(len(nomes), 5))
    for i, n in enumerate(nomes):
        cols[i % len(cols)].button(n, key=f"chip_{ctx}_{kind}_{n}", on_click=abrir, args=(kind, n))


def infobox(titulo, subtitulo, linhas):
    h = f"<div class='ib'><div class='ib-t'>{esc(titulo)}</div><div class='ib-s'>{esc(subtitulo)}</div><table>"
    for k, v in linhas:
        h += f"<tr><th>{esc(k)}</th><td>{fmt(v)}</td></tr>"
    st.markdown(h + "</table></div>", unsafe_allow_html=True)


def topo(kind):
    st.button(f"← Voltar para {SECAO[kind]}", on_click=fechar, key=f"voltar_{kind}")
    return st.columns([2.2, 1], gap="large")


def sub(titulo):
    st.markdown(f"### {titulo}")


def lead(texto):
    st.markdown(f"<p class='lead'>{texto}</p>", unsafe_allow_html=True)


def nao_encontrado(nome):
    st.warning(f"Não encontramos o artigo “{nome}”.")
    st.button("Voltar ao índice", on_click=fechar, key="nf_voltar")


# ──────────────────────────── Artigos ────────────────────────────
def art_mob(nome):
    m = q("mob", nome)
    if not m:
        return nao_encontrado(nome)
    biomas = q("mob_biomas", nome)
    dims = q("mob_dimensoes", nome)
    doms = q("mob_domesticacoes", nome)
    drops = q("mob_drops", nome)
    esq, dir_ = topo("mob")
    extra = {
        "Hostil": [("Sensível ao sol", "sensibilidade_ao_sol"), ("Nasce no escuro", "spawn_no_escuro"),
                   ("Barra de vida visível", "barra_de_vida_visivel"), ("É chefe", "e_boss")],
        "Pacífico": [("Domesticável", "domesticavel"), ("Foge do jogador", "comportamento_de_fuga"),
                     ("Montável", "montavel")],
        "Neutro": [("Domesticável", "domesticavel"), ("Já sofreu ataque", "sofreu_ataque")],
    }
    with dir_:
        linhas = [("Classe", m["classe_mob"]), ("Vida", m["vida"]), ("Dano base", m["dano_base"]),
                  ("Armadura", m["armadura"]), ("Velocidade", m["velocidade"]), ("Pulo", m["pulo"]),
                  ("Hitbox", m["hitbox"]), ("Fôlego", m["folego"]), ("XP dropável", m["xp_dropavel"]),
                  ("Raio de detecção", m["raio_de_deteccao"]), ("Procurável", m["prociavel"]),
                  ("Carrega item", sim(m["item_carregavel"])),
                  ("Afetado pelo efeito", f"{m['efeito']} (nível {m['nivel']})" if m["efeito"] else None)]
        linhas += [(r, m[c]) for r, c in extra.get(m["classe_mob"], [])]
        infobox(nome, f"Mob {m['classe_mob'].lower()}", linhas)
    with esq:
        st.title(nome)
        t = (f"<b>{esc(nome)}</b> é um mob <b>{esc(m['classe_mob'].lower())}</b> com <b>{m['vida']}</b> pontos "
             f"de vida e velocidade {m['velocidade']}. ")
        t += f"Causa {m['dano_base']} de dano base. " if m["dano_base"] else "Não causa dano direto. "
        if biomas:
            t += (f"Nasce em {len(biomas)} bioma(s), principalmente em <b>{esc(biomas[0]['bioma'])}</b> "
                  f"(taxa {biomas[0]['taxa_de_spawn']}). ")
        if drops:
            t += f"Ao morrer, pode dropar {esc(', '.join(d['item'] for d in drops))}. "
        if doms:
            t += f"Já foi domesticado {len(doms)} vez(es) pelos jogadores."
        lead(t)
        sub("Onde aparece")
        st.markdown("**Biomas**")
        tabela(biomas, "bioma", "bioma", key=f"mob_{nome}_b")
        st.markdown("**Dimensões**")
        tabela(dims, "dimensao", "dimensao", key=f"mob_{nome}_d")
        sub("Drops")
        tabela(drops, "item", "item", key=f"mob_{nome}_drop")
        sub("Domesticações")
        tabela(doms, "jogador", "jogador", key=f"mob_{nome}_j")
        if m["efeito"]:
            sub("Veja também")
            st.caption("Efeito que afeta este mob")
            chips("efeito", [m["efeito"]], f"mob_{nome}")


def art_item(nome):
    i = q("item", nome)
    if not i:
        return nao_encontrado(nome)
    classes = i["classes"]
    feita_por = q("item_feito_por", nome)
    receitas = q("item_usado_em", nome)
    slots = q("item_slots", nome)
    drops = q("item_drops", nome)
    esq, dir_ = topo("item")
    with dir_:
        linhas = [("Raridade", i["raridade"]), ("Categoria", i["categoria"]), ("Dano base", i["dano_base"]),
                  ("Área de ataque", i["area_de_ataque"]), ("Repulsão", i["repulsao"]),
                  ("Pilha máxima", i["pilha_maxima"])]
        if i["efeito_nome"]:
            linhas += [("Efeito", f"{i['efeito_nome']} (nível {i['nivel']})"), ("Duração do efeito", i["tempo_de_efeito"])]
        if i["categoria"] == "Consumível":
            linhas += [("Lançável", i["lancavel"]), ("Fome recuperada", i["fome_recuperada"])]
        if i["categoria"] == "Desgastável":
            linhas += [("Durabilidade", i["durabilidade"]), ("Equipável", i["equipavel"]),
                       ("Encantamento", i["encantamento"])]
        infobox(nome, f"Item {i['raridade'].lower()}", linhas)
    with esq:
        st.title(nome)
        t = f"<b>{esc(nome)}</b> é um item <b>{esc(i['raridade'].lower())}</b> ({esc(i['categoria'].lower())}). "
        if classes:
            t += f"Pertence à classe {esc(', '.join(classes))}. "
        if i["categoria"] == "Consumível":
            t += (f"Recupera {i['fome_recuperada']} de fome. " if i["fome_recuperada"]
                  else ("Pode ser lançado. " if i["lancavel"] else ""))
        if i["categoria"] == "Desgastável":
            t += f"Aguenta {i['durabilidade']} usos. "
        if i["efeito_nome"]:
            t += f"Concede o efeito <b>{esc(i['efeito_nome'])}</b> por {i['tempo_de_efeito']} ticks."
        lead(t)
        sub("Como fabricar")
        tabela(feita_por, "receita", "receita", key=f"item_{nome}_f")
        sub("Receitas que usam este item")
        tabela(receitas, "receita", "receita", key=f"item_{nome}_r")
        sub("Inventários onde está guardado")
        tabela(slots, "jogador", "jogador", key=f"item_{nome}_s")
        sub("Dropado por")
        tabela(q("item_dropado_por", nome), "mob", "mob", key=f"item_{nome}_mob")
        sub("Coletado por")
        tabela(q("item_coletado_por", nome), "jogador", "jogador", key=f"item_{nome}_col")
        sub("Entidades dropadas no mundo")
        tabela(drops, key=f"item_{nome}_d")
        if i["efeito_nome"]:
            sub("Veja também")
            st.caption("Efeito associado")
            chips("efeito", [i["efeito_nome"]], f"item_{nome}")


def art_bloco(nome):
    b = q("bloco", nome)
    if not b:
        return nao_encontrado(nome)
    gen = q("bloco_geracao", nome)
    slot = q("bloco_slot", b["inventario"], b["numero_slot"])
    esq, dir_ = topo("bloco")
    with dir_:
        infobox(nome, "Bloco", [
            ("Durabilidade", b["durabilidade"]), ("Condição de quebra", b["condicao_de_quebra"]),
            ("Hitbox", b["hitbox"]), ("Dropável", b["dropavel"]), ("Interagível", b["interagivel"]),
            ("Quebrável", b["quebravel"]), ("Coletável", b["coletavel"]),
            ("Slot de referência", f"Slot {b['numero_slot']} do inventário {b['inventario']}")])
    with esq:
        st.title(nome)
        t = (f"<b>{esc(nome)}</b> é um bloco com durabilidade <b>{b['durabilidade']}</b>"
             f"{' e pode ser quebrado' if b['quebravel'] else ' e não pode ser quebrado'}"
             f"{', soltando item ao ser destruído' if b['dropavel'] else ''}. ")
        if gen:
            t += f"Gera-se naturalmente em <b>{esc(gen[0]['bioma'])}</b> (taxa {gen[0]['taxa_de_geracao']})."
        else:
            t += "Não é gerado naturalmente em nenhum bioma cadastrado."
        lead(t)
        sub("Onde é gerado")
        tabela(gen, "bioma", "bioma", key=f"bloco_{nome}_g")
        sub("Colocado por")
        tabela(q("bloco_colocado_por", nome), "jogador", "jogador", key=f"bloco_{nome}_c")
        sub("Slot de inventário associado")
        tabela(slot, "item", "item", key=f"bloco_{nome}_s")


def art_bioma(nome):
    b = q("bioma", nome)
    if not b:
        return nao_encontrado(nome)
    est = b["estruturas"]
    mobs = q("bioma_mobs", nome)
    blocos = q("bioma_blocos", nome)
    esq, dir_ = topo("bioma")
    with dir_:
        infobox(nome, f"Bioma de {b['dimensao']}", [
            ("Dimensão", b["dimensao"]), ("Mundo", b["nome_mundo"]), ("Jogador", b["jogador"]),
            ("Altitude média", b["altitude_media"]), ("Temperatura", b["temperatura"]),
            ("Precipitação", b["tipo_de_precipitacao"]), ("Cor da folhagem", b["cor_da_folhagem"]),
            ("Cor da água", b["cor_da_agua"]), ("Dificuldade do mundo", b["dificuldade"])])
    with esq:
        st.title(nome)
        t = (f"<b>{esc(nome)}</b> é um bioma de altitude média <b>{b['altitude_media']}</b> e temperatura "
             f"<b>{b['temperatura']}</b>, com precipitação do tipo {esc((b['tipo_de_precipitacao'] or 'nenhuma').lower())}. "
             f"Fica na dimensão <b>{esc(b['dimensao'])}</b>, do mundo “{esc(b['nome_mundo'])}”. ")
        if est:
            t += f"Abriga {len(est)} estrutura(s), como {esc(est[0]['estrutura'])}."
        lead(t)
        sub("Estruturas")
        tabela(est, "estrutura", "estrutura", key=f"bioma_{nome}_e")
        sub("Mobs que nascem aqui")
        tabela(mobs, "mob", "mob", key=f"bioma_{nome}_m")
        sub("Blocos gerados")
        tabela(blocos, "bloco", "bloco", key=f"bioma_{nome}_b")
        sub("Veja também")
        st.caption("Dimensão e jogador")
        chips("dimensao", [b["dimensao"]], f"bioma_{nome}")
        chips("jogador", [b["jogador"]], f"bioma_{nome}")


def art_dimensao(nome):
    d = q("dimensao", nome)
    if not d:
        return nao_encontrado(nome)
    portais = d["portais"]
    mobs = q("dimensao_mobs", nome)
    biomas = q("dimensao_biomas", nome)
    baus = q("dimensao_baus", nome)
    esq, dir_ = topo("dimensao")
    with dir_:
        infobox(nome, f"Dimensão de “{d['nome_mundo']}”", [
            ("Mundo", d["nome_mundo"]), ("Jogador", d["jogador"]), ("Seed", d["seed"]),
            ("Dificuldade", d["dificuldade"]), ("Modo", d["modo"]), ("Tipo de mundo", d["tipo_mundo"]),
            ("Comandos permitidos", d["permitir_comandos"]), ("Gera estruturas", d["gerar_estruturas"]),
            ("Aparência", d["aparencia_visual"]), ("Pode dormir", d["pode_dormir"])])
    with esq:
        st.title(nome)
        lead(f"<b>{esc(nome)}</b> é a dimensão do mundo <b>{esc(d['nome_mundo'])}</b>, jogado por "
             f"<b>{esc(d['jogador'])}</b> em modo {esc(d['modo'].lower())} e dificuldade {esc(d['dificuldade'].lower())}. "
             f"Tem {len(biomas)} bioma(s), {len(portais)} portal(is) e {len(baus)} baú(s) cadastrado(s).")
        sub("Biomas")
        tabela(biomas, "bioma", "bioma", key=f"dim_{nome}_b")
        sub("Mobs que nascem na dimensão")
        tabela(mobs, "mob", "mob", key=f"dim_{nome}_m")
        sub("Portais")
        tabela(portais, key=f"dim_{nome}_p")
        sub("Baús")
        tabela(baus, key=f"dim_{nome}_c")
        sub("Veja também")
        st.caption("Jogador do mundo")
        chips("jogador", [d["jogador"]], f"dim_{nome}")


def art_jogador(nome):
    j = q("jogador", nome)
    if not j:
        return nao_encontrado(nome)
    itens = q("jogador_itens", j["inventario"])
    mobs = q("jogador_mobs", nome)
    coletas = q("jogador_coletas", nome)
    blocos = q("jogador_blocos", nome)
    esq, dir_ = topo("jogador")
    with dir_:
        infobox(nome, "Jogador", [
            ("Vida", j["vida"]), ("Dano base", j["dano_base"]), ("Fome", j["fome"]),
            ("Experiência", j["experiencia"]), ("Fôlego", j["folego"]), ("Armadura", j["armadura"]),
            ("Velocidade", j["velocidade"]), ("Pulo", j["pulo"]),
            ("Efeito ativo", f"{j['efeito']} (nível {j['nivel']})" if j["efeito"] else None), ("Mundo", j["nome_mundo"]),
            ("Modo", j["modo"]), ("Slots do inventário", j["numero_de_slots"]),
            ("Hotbar selecionada", j["slot_hotbar_selecionado"])])
    with esq:
        st.title(nome)
        t = (f"<b>{esc(nome)}</b> tem <b>{j['vida']}</b> de vida, <b>{j['experiencia']}</b> de experiência e "
             f"armadura {j['armadura']}. ")
        if j["nome_mundo"]:
            t += f"Joga em “{esc(j['nome_mundo'])}” ({esc(j['modo'].lower())}, dificuldade {esc(j['dificuldade'].lower())}). "
        t += (f"Já domesticou {len(mobs)} mob(s), coletou {len(coletas)} tipo(s) de item, colocou "
              f"{len(blocos)} tipo(s) de bloco e carrega {len(itens)} tipo(s) de item.")
        lead(t)
        sub("Inventário")
        tabela(itens, "item", "item", key=f"jog_{nome}_i")
        sub("Itens coletados")
        tabela(coletas, "item", "item", key=f"jog_{nome}_col")
        sub("Blocos colocados")
        tabela(blocos, "bloco", "bloco", key=f"jog_{nome}_bl")
        sub("Mobs domesticados")
        tabela(mobs, "mob", "mob", key=f"jog_{nome}_m")
        sub("Veja também")
        st.caption("Efeito e dimensão")
        chips("efeito", [j["efeito"]], f"jog_{nome}")
        chips("dimensao", [j["dimensao"]], f"jog_{nome}")


def art_efeito(nome):
    e = q("efeito", nome)
    if not e:
        return nao_encontrado(nome)
    jog = q("efeito_jogadores", nome)
    itens = q("efeito_itens", nome)
    mobs = q("efeito_mobs", nome)
    esq, dir_ = topo("efeito")
    with dir_:
        infobox(nome, f"Efeito {e['tipo_de_efeito'].lower()}", [
            ("Nível", e["nivel"]), ("Tipo", e["tipo_de_efeito"]), ("Duração", e["tempo_de_efeito"])])
    with esq:
        st.title(nome)
        lead(f"<b>{esc(nome)}</b> é um efeito <b>{esc(e['tipo_de_efeito'].lower())}</b> de nível {e['nivel']} que dura "
             f"{e['tempo_de_efeito']} ticks. Está ligado a {len(jog)} jogador(es), {len(itens)} item(ns) "
             f"e afeta {len(mobs)} mob(s).")
        sub("Jogadores")
        tabela(jog, "jogador", "jogador", key=f"ef_{nome}_j")
        sub("Itens")
        tabela(itens, "item", "item", key=f"ef_{nome}_i")
        sub("Mobs afetados")
        tabela(mobs, "mob", "mob", key=f"ef_{nome}_m")


def art_receita(nome):
    r = q("receita", nome)
    if not r:
        return nao_encontrado(nome)
    ing = q("receita_ingredientes", nome)
    outras = q("receita_outras", r["item_resultado"], nome)
    esq, dir_ = topo("receita")
    titulo = nome.replace("_", " ")
    tempo = r["tempo_para_o_crafting"]
    comb = [x for x in ing if x["combustivel"]]
    entradas = [x for x in ing if not x["combustivel"]]
    with dir_:
        linhas = [("Estação", r["tipo_de_crafting"]), ("Produz", f"{r['quantidade_resultado']}× {r['item_resultado']}")]
        if tempo is not None:  # bancada e estações instantâneas não têm tempo
            linhas.append(("Tempo", f"{tempo} s"))
        linhas.append(("Ingredientes", len(entradas)))
        if comb:
            linhas.append(("Combustível", ", ".join(x["item"] for x in comb)))
        elif r["tipo_de_crafting"] in ("Fogueira",):
            linhas.append(("Combustível", "Não usa"))
        infobox(titulo, "Receita de crafting", linhas)
    with esq:
        st.title(titulo)
        t = (f"Receita feita na estação <b>{esc(r['tipo_de_crafting'].lower())}</b>: produz "
             f"<b>{r['quantidade_resultado']}× {esc(r['item_resultado'])}</b> usando {len(entradas)} ingrediente(s). ")
        if comb:
            t += f"Consome <b>{esc(comb[0]['item'])}</b> como combustível. "
        t += f"O processo leva {tempo} segundo(s)." if tempo is not None else "É instantânea, sem tempo de espera."
        lead(t)
        sub("Como fazer")
        def slot(x, extra=""):
            return f"<div class='slot{extra}'>{esc(x['item'])}<b>×{x['quantidade']}</b></div>"
        res = ("<div class='grade' style='grid-template-columns:92px'>"
               f"<div class='slot'>{esc(r['item_resultado'])}<b>×{r['quantidade_resultado']}</b></div></div>")
        if r["tipo_de_crafting"] == "Bancada":
            cel = {x["posicao_slot"]: x for x in entradas}
            entrada = "<div class='grade'>" + "".join(
                slot(cel[n]) if n in cel else "<div class='slot'></div>" for n in range(1, 10)) + "</div>"
        else:
            entrada = ("<div class='grade' style='grid-template-columns:repeat(%d,92px)'>" % max(len(entradas), 1)
                       + "".join(slot(x) for x in entradas) + "</div>")
            if comb:
                entrada = ("<div class='coluna'>" + entrada
                           + "<div class='grade' style='grid-template-columns:92px'>"
                           + "".join(slot({"item": "🔥 " + x["item"], "quantidade": x["quantidade"]}, " comb") for x in comb)
                           + "</div></div>")
        st.markdown(f"<div class='linha'>{entrada}<span class='seta'>=</span>{res}</div>", unsafe_allow_html=True)
        if comb:
            st.caption("O slot marrom com chama é o combustível.")
        sub("Ingredientes")
        tabela(ing, "item", "item", key=f"rec_{nome}_i")
        sub("Outras formas de obter o mesmo item")
        tabela(outras, "receita", "receita", key=f"rec_{nome}_o")
        sub("Veja também")
        st.caption("Item produzido")
        chips("item", [r["item_resultado"]], f"rec_{nome}")


def art_estrutura(nome):
    var = q("estrutura", nome)
    if not var:
        return nao_encontrado(nome)
    titulo = nome.replace("_", " ")
    biomas = sorted({v["bioma"] for v in var})
    dims = sorted({v["dimensao"] for v in var})
    ext = [v["extensao"] for v in var]
    maior = max(var, key=lambda v: v["extensao"])
    esq, dir_ = topo("estrutura")
    with dir_:
        infobox(titulo, "Estrutura", [
            ("Variantes", len(var)), ("Biomas", ", ".join(biomas)), ("Dimensões", ", ".join(dims)),
            ("Extensão mínima", min(ext)), ("Extensão máxima", max(ext)),
            ("Extensão média", round(sum(ext) / len(ext), 1))])
    with esq:
        st.title(titulo)
        t = (f"<b>{esc(titulo)}</b> é uma estrutura gerada em <b>{len(var)}</b> variante(s), "
             f"em {len(biomas)} bioma(s): {esc(', '.join(biomas))}. ")
        if len(var) > 1:
            t += (f"A maior é a variante <b>{esc(maior['variante'])}</b>, com extensão {maior['extensao']}, "
                  f"no bioma {esc(maior['bioma'])}.")
        else:
            t += f"Tem extensão {maior['extensao']} e fica na dimensão {esc(maior['dimensao'])}, do mundo “{esc(maior['nome_mundo'])}”."
        lead(t)
        sub("Variantes")
        tabela(var, "bioma", "bioma", key=f"est_{nome}_v")
        sub("Veja também")
        st.caption("Biomas e dimensões onde aparece")
        chips("bioma", biomas, f"est_{nome}")
        chips("dimensao", dims, f"est_{nome}")


ARTIGOS = {"mob": art_mob, "item": art_item, "bloco": art_bloco, "bioma": art_bioma,
           "dimensao": art_dimensao, "jogador": art_jogador, "efeito": art_efeito, "receita": art_receita,
           "estrutura": art_estrutura}

# ──────────────────────────── Índices ────────────────────────────
INDICES = {  # seção: (tipo do artigo, coluna com o nome, coluna de filtro, descrição, função em banco.py)
    "Mobs": ("mob", "nome", "classe_mob", "Todos os mobs cadastrados, agrupados por classe. Clique em uma linha para abrir o artigo.",
             "indice_mobs"),
    "Itens": ("item", "nome", "categoria", "Itens, poções, alimentos e ferramentas do jogo.", "indice_itens"),
    "Blocos": ("bloco", "nome", "quebravel", "Blocos e a quantidade de biomas em que aparecem.", "indice_blocos"),
    "Biomas": ("bioma", "nome", "tipo_de_precipitacao", "Biomas, com a dimensão e o mundo a que pertencem.", "indice_biomas"),
    "Mundos e dimensões": ("dimensao", "nome", "dificuldade", "Cada dimensão com o mundo e o jogador dono dela.",
                           "indice_dimensoes"),
    "Jogadores": ("jogador", "nickname", "modo", "Jogadores ordenados por experiência.", "indice_jogadores"),
    "Efeitos": ("efeito", "nome", "tipo_de_efeito", "Efeitos de status aplicados a jogadores e itens.", "indice_efeitos"),
    "Receitas": ("receita", "receita", "tipo_de_crafting", "Receitas por estação (bancada, fornalha, alto-forno e outras). Só as estações de cozimento têm tempo.",
                 "indice_receitas"),
    "Estruturas": ("estrutura", "estrutura", "bioma", "Estruturas e suas variantes, com o bioma onde cada uma aparece. Clique para abrir o artigo.",
                   "indice_estruturas"),
}


def pagina_indice(secao):
    kind, name_col, filtro, intro, funcao = INDICES[secao]
    st.title(secao)
    st.caption(intro)
    d = pd.DataFrame(q(funcao))
    c1, c2 = st.columns([2, 1])
    texto = c1.text_input("Filtrar por nome", key=f"f_{secao}", placeholder="Digite parte do nome")
    if texto:
        d = d[d[name_col].map(lambda v: sem_acento(texto) in sem_acento(v))]
    if filtro:
        opcoes = sorted(pd.DataFrame(q(funcao))[filtro].dropna().unique(), key=str)
        sel = c2.multiselect(LABELS.get(filtro, filtro), opcoes, key=f"m_{secao}")
        if sel:
            d = d[d[filtro].isin(sel)]
    tabela(d.to_dict("records"), name_col, kind, key=f"idx_{secao}")


# ──────────────────────────── Busca, início e estatísticas ────────────────────────────
def pagina_busca(termo):
    st.title(f"Busca: {termo}")
    t = sem_acento(termo)
    achados = [r for r in q("nomes") if t in sem_acento(r["nome"]) or t in sem_acento(r["detalhe"])]
    if not achados:
        st.info("Nada encontrado. Tente outra palavra, como o nome de um mob, item, bioma ou jogador.")
        return
    st.caption(f"{len(achados)} artigo(s) encontrado(s). Clique em uma linha para abrir.")
    rows = [{"tipo": KIND_LABEL[r["tipo"]], "nome": r["nome"], "detalhe": r["detalhe"]} for r in achados]
    tabela(rows, targets=[(r["tipo"], r["nome"]) for r in achados], key="busca_res")


def pagina_inicio():
    st.title("Minecraftpédia")
    lead("A enciclopédia do nosso banco de dados de Minecraft, agora em MongoDB. Cada artigo é montado em tempo real "
         "com consultas e agregações que cruzam mobs, biomas, dimensões, jogadores, itens e receitas. Use a busca ao lado ou escolha uma categoria.")
    n = q("contagens")
    cols = st.columns(7)
    for c, (k, v) in zip(cols, n.items()):
        c.metric(k.capitalize(), v)

    sub("Você sabia?")
    f1, f2, f3, f4 = q("curiosidades")
    a, b = st.columns(2)
    with a:
        if f1:
            st.markdown(f"- O mob que mais aparece é o **{f1['mob']}**, com taxa de spawn somada de {f1['total']}.")
        if f2:
            st.markdown(f"- **{f2['nickname']}** é quem mais tem experiência ({f2['experiencia']}), no mundo “{f2['nome_mundo']}”.")
    with b:
        if f3:
            st.markdown(f"- **{f3['jogador']}** é o maior domesticador, com {f3['n']} mob(s).")
        if f4:
            st.markdown(f"- O bioma mais quente é **{f4['nome']}** ({f4['temperatura']} graus), na dimensão {f4['dimensao']}.")
    ca, cb, cc, cd = st.columns(4)
    if f1:
        ca.button(f1["mob"], key="d1", on_click=abrir, args=("mob", f1["mob"]))
    if f2:
        cb.button(f2["nickname"], key="d2", on_click=abrir, args=("jogador", f2["nickname"]))
    if f3:
        cc.button(f3["jogador"], key="d3", on_click=abrir, args=("jogador", f3["jogador"]))
    if f4:
        cd.button(f4["nome"], key="d4", on_click=abrir, args=("bioma", f4["nome"]))

    sub("Explorar")
    cats = SECOES[1:]
    for linha in range(0, len(cats), 5):
        cs = st.columns(5)
        for c, s in zip(cs, cats[linha:linha + 5]):
            c.button(s, key=f"cat_{s}", on_click=ir, args=(s,))
    st.button("Artigo aleatório", key="aleatorio", on_click=lambda: abrir(
        *(lambda r: (r["tipo"], r["nome"]))(random.choice(q("nomes")))))


def pagina_estatisticas():
    st.title("Estatísticas")
    st.caption("Resumos calculados com agrupamentos e junções sobre o banco.")

    def grafico(titulo, funcao, indice, valor):
        st.markdown(f"**{titulo}**")
        d = pd.DataFrame(q(funcao))
        d = d.rename(columns=lambda c: LABELS.get(c, c))
        st.bar_chart(d.set_index(LABELS.get(indice, indice))[LABELS.get(valor, valor)])

    c1, c2 = st.columns(2)
    with c1:
        grafico("Taxa de spawn de mobs por bioma", "est_spawn_por_bioma", "bioma", "spawn_total")
        grafico("Experiência por jogador", "est_experiencia", "nickname", "experiencia")
        grafico("Vida média por classe de mob", "est_vida_media", "classe_mob", "vida_media")
    with c2:
        grafico("Mobs domesticados por jogador", "est_domesticados", "nickname", "mobs_domesticados")
        grafico("Temperatura por bioma", "est_temperatura", "nome", "temperatura")
        grafico("Receitas por estação de crafting", "est_receitas_por_estacao", "tipo_de_crafting", "receitas")
        grafico("Mundos por dificuldade", "est_mundos_por_dificuldade", "dificuldade", "mundos")


# ──────────────────────────── Programa principal ────────────────────────────
if not _config("MONGODB_URI"):
    st.error("A variável MONGODB_URI não foi encontrada.")
    st.markdown("Defina a connection string do MongoDB Atlas como variável de ambiente ou em `.streamlit/secrets.toml`:")
    st.code('MONGODB_URI = "mongodb+srv://usuario:senha@cluster0.xxxxx.mongodb.net/"\nMONGODB_DB = "minecraftpedia"',
            language="toml")
    st.stop()

st.session_state.setdefault("nav", "Início")
st.session_state.setdefault("entidade", None)
st.session_state.setdefault("busca", "")

with st.sidebar:
    st.markdown("## ⛏️ Minecraftpédia")
    st.text_input("Buscar na wiki", key="busca", placeholder="Zumbi, picareta, vila")
    st.radio("Seções", SECOES, key="nav", on_change=trocar_secao, label_visibility="collapsed")

try:
    termo = st.session_state.busca.strip()
    if termo:
        pagina_busca(termo)
    elif st.session_state.entidade:
        kind, nome = st.session_state.entidade
        ARTIGOS[kind](nome)
    elif st.session_state.nav == "Início":
        pagina_inicio()
    elif st.session_state.nav == "Estatísticas":
        pagina_estatisticas()
    else:
        pagina_indice(st.session_state.nav)
except PyMongoError as erro:
    st.error("Não foi possível consultar o banco de dados.")
    st.caption("Confira se `python migrar.py` já foi executado no Atlas, se a MONGODB_URI está correta e se o IP "
               "do servidor está liberado em Network Access (0.0.0.0/0 para o Streamlit Cloud).")
    with st.expander("Detalhes do erro"):
        st.code(str(erro))
