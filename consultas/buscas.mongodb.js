// Buscas do Trabalho 3 de BD I em MongoDB (gerado por consultas/buscas.py)
// Uso: mongosh "$MONGODB_URI/minecraftpedia" consultas/buscas.mongodb.js

// T3.1 Nome e nível dos jogadores que coletaram mais de 2 itens
// JOIN + GROUP BY + HAVING COUNT > 2 -> $size do array embutido coletas com $expr (sem junção)
printjson(db.jogadores.aggregate([
  { $match: { $expr: { $gt: [{ $size: "$coletas" }, 2] } } },
  {
    $project: {
      _id: 0,
      nickname: "$nickname",
      nivel: "$experiencia",
      itens_coletados: { $size: "$coletas" },
      quantidade_total: { $sum: "$coletas.quantidade" }
    }
  },
  { $sort: { itens_coletados: -1, nickname: 1 } }
]).toArray());

// T3.2 Jogadores que colocaram mais de 2 blocos distintos
// JOIN + GROUP BY + HAVING COUNT(DISTINCT) -> $setUnion (distintos) + $size + $match
printjson(db.jogadores.aggregate([
  {
    $project: {
      _id: 0,
      nickname: "$nickname",
      blocos_diferentes: { $size: { $setUnion: ["$blocos_colocados.bloco"] } }
    }
  },
  { $match: { blocos_diferentes: { $gt: 2 } } },
  { $sort: { blocos_diferentes: -1, nickname: 1 } }
]).toArray());

// T3.3 Mobs que dropam itens usados no craft de outros itens
// 5 JOINs + GROUP BY + COUNT(DISTINCT) -> $unwind dos drops + $lookup com pipeline em receitas ($unwind dos ingredientes + $group) + $lookup em itens
printjson(db.mobs.aggregate([
  { $unwind: "$drops" },
  {
    $lookup: {
      from: "receitas",
      let: { item: "$drops.item" },
      pipeline: [
        { $unwind: "$ingredientes" },
        {
          $match: {
            $expr: {
              $and: [
                { $eq: ["$ingredientes.item", "$$item"] },
                { $eq: ["$ingredientes.combustivel", false] },
                { $ne: ["$item_resultado", "$$item"] }
              ]
            }
          }
        },
        { $group: { _id: "$item_resultado" } }
      ],
      as: "craftaveis"
    }
  },
  { $match: { $expr: { $gt: [{ $size: "$craftaveis" }, 0] } } },
  { $lookup: { from: "itens", localField: "drops.item", foreignField: "nome", as: "it" } },
  { $unwind: "$it" },
  {
    $project: {
      _id: 0,
      mob: "$nome",
      tipo_mob: "$classe_mob",
      item: "$drops.item",
      tipo_item: {
        $reduce: {
          input: "$it.classes",
          initialValue: "",
          in: {
            $cond: [{ $eq: ["$$value", ""] }, "$$this", { $concat: ["$$value", ", ", "$$this"] }]
          }
        }
      },
      itens_craftaveis: { $size: "$craftaveis" }
    }
  },
  { $sort: { mob: 1, item: 1 } }
]).toArray());

// A1. Ficha de um mob com a sua especialização (Lobo)
// 3 LEFT JOIN com as tabelas de especialização -> 1 find, os subtipos já estão no documento
printjson(db.mobs.aggregate([
  { $match: { nome: "Lobo" } },
  {
    $project: {
      _id: 0,
      nome: "$nome",
      classe_mob: "$classe_mob",
      vida: "$vida",
      dano_base: "$dano_base",
      e_boss: { $ifNull: ["$hostil.e_boss", null] },
      montavel: { $ifNull: ["$pacifico.montavel", null] },
      domesticavel: { $ifNull: ["$pacifico.domesticavel", "$neutro.domesticavel", null] },
      sofreu_ataque: { $ifNull: ["$neutro.sofreu_ataque", null] }
    }
  }
]).toArray());

// A2. Biomas onde a Aranha nasce, com a dimensão de cada bioma
// JOIN geração x bioma -> $unwind do array embutido + $lookup
printjson(db.mobs.aggregate([
  { $match: { nome: "Aranha" } },
  { $unwind: "$spawn_biomas" },
  {
    $lookup: { from: "biomas", localField: "spawn_biomas.bioma", foreignField: "nome", as: "b" }
  },
  { $unwind: "$b" },
  {
    $project: {
      _id: 0,
      bioma: "$spawn_biomas.bioma",
      dimensao: "$b.dimensao",
      temperatura: "$b.temperatura",
      taxa_de_spawn: "$spawn_biomas.taxa_de_spawn"
    }
  },
  { $sort: { taxa_de_spawn: -1, bioma: 1 } }
]).toArray());

// A3. Quem domesticou ovelhas, quando e em qual mundo
// JOIN + LEFT JOIN -> $unwind das domesticações embutidas no jogador + $lookup em mundos
printjson(db.jogadores.aggregate([
  { $match: { "domesticacoes.mob": "Ovelha" } },
  { $unwind: "$domesticacoes" },
  { $match: { "domesticacoes.mob": "Ovelha" } },
  { $lookup: { from: "mundos", localField: "nickname", foreignField: "jogador", as: "mu" } },
  { $unwind: { path: "$mu", preserveNullAndEmptyArrays: true } },
  {
    $project: {
      _id: 0,
      data_domesticacao: "$domesticacoes.data_domesticacao",
      name_tag: "$domesticacoes.name_tag",
      jogador: "$nickname",
      nome_mundo: { $ifNull: ["$mu.nome", null] }
    }
  },
  { $sort: { data_domesticacao: 1 } }
]).toArray());

// A4. Ficha de um jogador: efeito ativo, inventário e mundo (Notch03)
// 5 JOINs, um deles por FK composta (efeito, nível) -> $lookup com let/pipeline e $expr
printjson(db.jogadores.aggregate([
  { $match: { nickname: "Notch03" } },
  {
    $lookup: {
      from: "efeitos",
      let: { n: "$efeito.nome", l: "$efeito.nivel" },
      pipeline: [{ $match: { $expr: { $and: [{ $eq: ["$nome", "$$n"] }, { $eq: ["$nivel", "$$l"] }] } } }],
      as: "ef"
    }
  },
  {
    $lookup: { from: "inventarios", localField: "inventario", foreignField: "id_inventario", as: "inv" }
  },
  { $unwind: "$inv" },
  { $lookup: { from: "mundos", localField: "nickname", foreignField: "jogador", as: "mu" } },
  { $unwind: { path: "$mu", preserveNullAndEmptyArrays: true } },
  {
    $project: {
      _id: 0,
      nickname: "$nickname",
      experiencia: "$experiencia",
      efeito: { $ifNull: [{ $first: "$ef.nome" }, null] },
      tipo_de_efeito: { $ifNull: [{ $first: "$ef.tipo_de_efeito" }, null] },
      numero_de_slots: "$inv.numero_de_slots",
      slot_hotbar_selecionado: { $ifNull: ["$inv.jogador.slot_hotbar_selecionado", null] },
      nome_mundo: { $ifNull: ["$mu.nome", null] },
      dimensao: { $ifNull: [{ $first: "$mu.dimensoes.nome" }, null] }
    }
  }
]).toArray());

// A5. Itens com categoria e classes
// 3 LEFT JOIN + GROUP BY + STRING_AGG -> campos embutidos + $cond + $reduce (sem junção)
printjson(db.itens.aggregate([
  {
    $project: {
      _id: 0,
      nome: "$nome",
      raridade: "$raridade",
      categoria: {
        $cond: [
          { $ifNull: ["$consumivel", false] },
          "Consumível",
          { $cond: [{ $ifNull: ["$desgastavel", false] }, "Desgastável", "Item comum"] }
        ]
      },
      classes: {
        $cond: [
          { $eq: [{ $size: "$classes" }, 0] },
          "—",
          {
            $reduce: {
              input: "$classes",
              initialValue: "",
              in: {
                $cond: [{ $eq: ["$$value", ""] }, "$$this", { $concat: ["$$value", ", ", "$$this"] }]
              }
            }
          }
        ]
      }
    }
  },
  { $sort: { nome: 1 } }
]).toArray());

// A6. Receitas com o número de ingredientes (sem contar o combustível)
// LEFT JOIN + GROUP BY + COUNT(...) FILTER -> $size de $filter sobre o array embutido
printjson(db.receitas.aggregate([
  {
    $project: {
      _id: 0,
      receita: "$receita",
      item_resultado: "$item_resultado",
      tipo_de_crafting: "$tipo_de_crafting",
      ingredientes: {
        $size: { $filter: { input: "$ingredientes", cond: { $eq: ["$$this.combustivel", false] } } }
      }
    }
  },
  { $sort: { tipo_de_crafting: 1, receita: 1 } }
]).toArray());

// A7. Ingredientes da receita do Alto-forno, com a raridade de cada item
// JOIN crafting_item x tipo_item -> $unwind dos ingredientes embutidos + $lookup em itens
printjson(db.receitas.aggregate([
  { $match: { receita: "Receita_Alto_Forno" } },
  { $unwind: "$ingredientes" },
  {
    $lookup: { from: "itens", localField: "ingredientes.item", foreignField: "nome", as: "ti" }
  },
  { $unwind: "$ti" },
  {
    $project: {
      _id: 0,
      posicao_slot: "$ingredientes.posicao_slot",
      item: "$ingredientes.item",
      raridade: "$ti.raridade",
      quantidade: "$ingredientes.quantidade",
      combustivel: "$ingredientes.combustivel"
    }
  },
  { $sort: { combustivel: 1, posicao_slot: 1 } }
]).toArray());

// A8. Mob que mais aparece (taxa de spawn em biomas + dimensões)
// subconsulta com UNION ALL + GROUP BY + ORDER BY/LIMIT -> $sum dos dois arrays do próprio documento
printjson(db.mobs.aggregate([
  {
    $project: {
      _id: 0,
      mob: "$nome",
      total: {
        $add: [{ $sum: "$spawn_biomas.taxa_de_spawn" }, { $sum: "$spawn_dimensoes.taxa_de_spawn" }]
      }
    }
  },
  { $match: { total: { $gt: 0 } } },
  { $sort: { total: -1, mob: 1 } },
  { $limit: 3 }
]).toArray());

// A9. Taxa de spawn total por bioma
// GROUP BY + SUM -> $unwind + $group
printjson(db.mobs.aggregate([
  { $unwind: "$spawn_biomas" },
  {
    $group: { _id: "$spawn_biomas.bioma", spawn_total: { $sum: "$spawn_biomas.taxa_de_spawn" } }
  },
  { $project: { _id: 0, bioma: "$_id", spawn_total: "$spawn_total" } },
  { $sort: { spawn_total: -1, bioma: 1 } }
]).toArray());

// A10. Vida média por classe de mob
// GROUP BY + AVG + ROUND -> $group com $avg + $round
printjson(db.mobs.aggregate([
  { $group: { _id: "$classe_mob", vida_media: { $avg: "$vida" } } },
  { $project: { _id: 0, classe_mob: "$_id", vida_media: { $round: ["$vida_media", 1] } } },
  { $sort: { classe_mob: 1 } }
]).toArray());

// A11. Mobs domesticados por jogador (incluindo quem não domesticou nenhum)
// LEFT JOIN + COUNT -> $size do array embutido (quem não tem fica com 0 naturalmente)
printjson(db.jogadores.aggregate([
  {
    $project: { _id: 0, nickname: "$nickname", mobs_domesticados: { $size: "$domesticacoes" } }
  },
  { $sort: { mobs_domesticados: -1, nickname: 1 } }
]).toArray());

// A12. Busca global: artigos cujo nome contém "pedra"
// UNION ALL de 8 tabelas + ILIKE -> $unionWith de 8 coleções + $regex
printjson(db.mobs.aggregate([
  { $project: { _id: 0, tipo: { $literal: "mob" }, nome: "$nome", detalhe: "$classe_mob" } },
  {
    $unionWith: {
      coll: "itens",
      pipeline: [
        {
          $project: { _id: 0, tipo: { $literal: "item" }, nome: "$nome", detalhe: "$raridade" }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "blocos",
      pipeline: [
        {
          $project: {
            _id: 0,
            tipo: { $literal: "bloco" },
            nome: "$nome",
            detalhe: { $cond: ["$quebravel", "Quebrável", "Inquebrável"] }
          }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "biomas",
      pipeline: [
        {
          $project: { _id: 0, tipo: { $literal: "bioma" }, nome: "$nome", detalhe: "$dimensao" }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "mundos",
      pipeline: [
        { $unwind: "$dimensoes" },
        {
          $project: { _id: 0, tipo: { $literal: "dimensao" }, nome: "$dimensoes.nome", detalhe: "$nome" }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "jogadores",
      pipeline: [
        {
          $lookup: { from: "mundos", localField: "nickname", foreignField: "jogador", as: "mu" }
        },
        { $unwind: { path: "$mu", preserveNullAndEmptyArrays: true } },
        {
          $project: {
            _id: 0,
            tipo: { $literal: "jogador" },
            nome: "$nickname",
            detalhe: { $ifNull: ["$mu.nome", "Jogador"] }
          }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "efeitos",
      pipeline: [
        {
          $project: { _id: 0, tipo: { $literal: "efeito" }, nome: "$nome", detalhe: "$tipo_de_efeito" }
        }
      ]
    }
  },
  {
    $unionWith: {
      coll: "receitas",
      pipeline: [
        {
          $project: {
            _id: 0,
            tipo: { $literal: "receita" },
            nome: "$receita",
            detalhe: "$tipo_de_crafting"
          }
        }
      ]
    }
  },
  { $match: { nome: { $regex: "pedra", $options: "i" } } }
]).toArray());

