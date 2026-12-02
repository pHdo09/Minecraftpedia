# Minecraftpédia (MongoDB)

Wiki navegável do banco de dados de Minecraft criado em Banco de Dados I e **migrado para MongoDB** em Banco de Dados II.
Cada artigo (mob, item, bloco, bioma, dimensão, jogador, efeito, receita) é montado em tempo real com consultas
e agregações no MongoDB (`$lookup`, `$unwind`, `$group`, `$unionWith`...). Há busca global que ignora acentos,
filtros, links entre artigos, receitas com grade de crafting e uma página de estatísticas.

**Tecnologias:** Streamlit (Community Cloud), Python, MongoDB Atlas, pymongo, pandas.

- **Aplicação:** https://minecraftpedia.streamlit.app/
- **Código:** https://github.com/pHdo09/Minecraftpedia
- **Grupo:** Pedro Henrique Ito Rocha, Felipe Tatsuyuki Matsuo, Gustavo Henrique de Oliveira Magalhães, Guilherme Bisse.

## Arquitetura
```
Navegador  →  Streamlit Community Cloud (app.py + banco.py)  →  MongoDB Atlas (banco "minecraftpedia")
```
`banco.py` concentra todas as consultas; `app.py` só monta as páginas. A connection string fica nos *Secrets*
do Streamlit (nunca no código nem no GitHub).

## Coleções
| Coleção | Veio das tabelas |
|---|---|
| `mobs` | TIPO_MOB (+ efeito que o afeta), TIPO_MOB_HOSTIL/PACÍFICO/NEUTRO, GERAÇÃO_MOB_BIOMA, GERAÇÃO_MOB_DIMENSÃO, MOB_DROPA_ITEM* |
| `itens` | TIPO_ITEM, TIPO_ITEM_CONSUMÍVEL/DESGASTÁVEL (com encantamento), ITEM_CLASSE |
| `receitas` | RECEITA_CRAFTING, CRAFTING_ITEM |
| `efeitos` | EFEITO |
| `mundos` | MUNDO, DIMENSÃO, DIMENSÃO_PORTAL |
| `biomas` | TIPO_BIOMA, TIPO_ESTRUTURA, GERAÇÃO_BLOCO_BIOMA |
| `blocos` | TIPO_BLOCO |
| `inventarios` | INVENTÁRIO, INVENTÁRIO_JOGADOR, INVENTÁRIO_BAÚ, SLOT_INVENTÁRIO |
| `jogadores` | JOGADOR, DOMESTICAÇÃO_MOB, COLETA*, JOGADOR_COLOCA_BLOCO* |
| `entidades_dinamicas` | ENTIDADE_DINÂMICA |

\* relações acrescentadas para as buscas do Trabalho 3 (`sql/complemento_trabalho3.sql`).

De onde vêm os dados:
1. o banco da Minecraftpédia (Parte 1), no Neon, ou os mesmos dados em `dados/*.json`;
2. o que só existia no MER/POPULATE original de BD I (`sql/bd1_original/`): efeito que afeta cada mob, encantamento,
   os 10 itens originais (poções), tipo de dimensão do baú;
3. o complemento do Trabalho 3 (`sql/complemento_trabalho3.sql`): coletas, blocos colocados e drops.

As regras de transformação estão em `migracao/transformar.py`; a validação (`$jsonSchema`) e os índices
(chaves primárias viram índices únicos) também.

## 1. Criar o banco no MongoDB Atlas (uma vez)
1. Crie uma conta em https://www.mongodb.com/cloud/atlas e um cluster **M0 (Free)**.
2. **Database Access** → crie um usuário com senha.
3. **Network Access** → *Add IP Address* → `0.0.0.0/0` (o Streamlit Cloud não tem IP fixo).
4. **Connect → Drivers** → copie a connection string `mongodb+srv://...`.

## 2. Migrar os dados
```bash
pip install -r requirements.txt
# Mac/Linux:  export MONGODB_URI="mongodb+srv://usuario:senha@cluster0.xxxxx.mongodb.net/"
# PowerShell: $env:MONGODB_URI="mongodb+srv://usuario:senha@cluster0.xxxxx.mongodb.net/"
```
**Opção A, direto do PostgreSQL antigo (Neon):**
```bash
pip install psycopg2-binary
export DATABASE_URL="postgresql://...?sslmode=require"
python migrar.py          # extrai as 27 tabelas, transforma, grava dados/*.json e carrega no Atlas
```
**Opção B, sem o PostgreSQL** (usa os documentos já convertidos em `dados/`):
```bash
python migrar.py --de-json
```
Os dois caminhos apagam e recriam as 10 coleções, com validação e índices. Pode rodar de novo quando quiser.

## 3. Rodar localmente
```bash
# com a MONGODB_URI definida, ou em .streamlit/secrets.toml (copie o .example)
streamlit run app.py
```

## 4. Deploy no Streamlit Community Cloud
1. Suba a pasta para um repositório **público** no GitHub (o `.gitignore` protege o `secrets.toml`).
2. Em https://share.streamlit.io → **Create app** → repositório, branch `main`, arquivo `app.py`.
   (Se o app da Parte 1 já está publicado, basta dar push: ele reinstala as dependências.)
3. Em **Advanced settings → Secrets** (ou depois em **Settings → Secrets**), troque a `DATABASE_URL` por:
   ```toml
   MONGODB_URI = "mongodb+srv://usuario:senha@cluster0.xxxxx.mongodb.net/"
   MONGODB_DB = "minecraftpedia"
   ```
4. **Deploy** (ou **Reboot app**).

## Buscas do Trabalho 3 em MongoDB
As 3 buscas do Grupo C (Minecraft):
1. nome e nível dos jogadores que coletaram mais de 2 itens;
2. jogadores e a quantidade de blocos diferentes colocados (só quem colocou mais de 2);
3. mobs que dropam itens usados no craft de outros itens, com o tipo do item e quantos itens ele ajuda a craftar.
```bash
python consultas/buscas.py           # executa as 3 buscas no Atlas
python consultas/buscas.py --todas   # e também as 12 consultas da aplicação
mongosh "$MONGODB_URI/minecraftpedia" consultas/buscas.mongodb.js   # tudo pelo mongosh
```
Cada busca em `consultas/buscas.py` tem a versão SQL ao lado da versão MongoDB.

## Estrutura
```
app.py                       aplicação Streamlit (páginas)
banco.py                     todas as consultas MongoDB usadas pelo app
migrar.py                    migração PostgreSQL → MongoDB (extrair, transformar, carregar)
migracao/transformar.py      regras tabela → coleção, $jsonSchema e índices
migracao/bd1_original.py     lê o POPULATE original de BD I e o complemento do Trabalho 3
dados/*.json                 documentos convertidos (Extended JSON; também servem para mongoimport --jsonArray)
consultas/buscas.py          buscas do Trabalho 3: SQL original + MongoDB
consultas/buscas.mongodb.js  as mesmas buscas para o mongosh
sql/                         DDL e POPULATE da Minecraftpédia (Parte 1)
sql/bd1_original/            DDL e POPULATE originais do Trabalho de BD I
sql/complemento_trabalho3.sql relações e dados acrescentados para as buscas do Trabalho 3
docs/                        MER e MREL de BD I
requirements.txt             dependências do app
.streamlit/config.toml       tema
```

Observações:
- Apps parados "dormem" no Community Cloud. Abra o link antes da apresentação; se aparecer o botão de acordar, clique nele.
- Os resultados ficam em cache por 5 minutos. Para ver uma mudança no banco na hora, use *Clear cache* (tecla `C`).
