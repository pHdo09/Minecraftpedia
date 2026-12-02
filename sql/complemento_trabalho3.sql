-- Complemento para as buscas do Trabalho 3 de BD I (Grupo C - Minecraft)
--
-- As três buscas pedidas usam relacionamentos que o MER/MREL não tinha completos:
--   1. "jogadores que coletaram mais de 2 itens": a relação COLETA existia (TIPO_ITEM.Nickname +
--      Quantidade), mas como FK no item ela só permitia um coletor por tipo de item e, nos dados,
--      cada jogador tinha coletado 1 item. Aqui ela vira uma tabela N:M própria.
--   2. "blocos diferentes colocados por jogador": relação nova JOGADOR -coloca- TIPO_BLOCO.
--   3. "mobs que dropam itens": relação nova TIPO_MOB -dropa- TIPO_ITEM.
-- As 10 primeiras coletas são as do POPULATE original (TIPO_ITEM.Nickname/Quantidade).
-- Identificadores sem acento para o script rodar direto no PostgreSQL.

CREATE TABLE coleta (
  jogador VARCHAR(50) NOT NULL REFERENCES jogador(nickname),
  item VARCHAR(50) NOT NULL REFERENCES tipo_item(nome),
  quantidade INT NOT NULL,
  PRIMARY KEY (jogador, item)
);

CREATE TABLE jogador_coloca_bloco (
  jogador VARCHAR(50) NOT NULL REFERENCES jogador(nickname),
  bloco VARCHAR(50) NOT NULL REFERENCES tipo_bloco(nome),
  quantidade INT NOT NULL,
  PRIMARY KEY (jogador, bloco)
);

CREATE TABLE mob_dropa_item (
  mob VARCHAR(50) NOT NULL REFERENCES tipo_mob(nome),
  item VARCHAR(50) NOT NULL REFERENCES tipo_item(nome),
  quantidade_maxima INT NOT NULL,
  PRIMARY KEY (mob, item)
);

INSERT INTO coleta (jogador, item, quantidade) VALUES
('Steve01', 'Velocidade', 1), ('Alex02', 'Lentidão', 1), ('Notch03', 'Força', 1),
('Herobrine04', 'Fraqueza', 1), ('Miner05', 'Regeneração', 1), ('Builder06', 'Veneno', 1),
('Explorer07', 'Fome', 1), ('Warrior08', 'Saturação', 1), ('Farmer09', 'Invisibilidade', 1),
('Enchanter10', 'Resistência', 1),
('Steve01', 'Tronco', 32), ('Steve01', 'Graveto', 16),
('Alex02', 'Areia', 64),
('Notch03', 'Diamante', 12), ('Notch03', 'Lingote de Ouro', 20), ('Notch03', 'Lingote de Netherita', 1),
('Miner05', 'Carvão', 48), ('Miner05', 'Minério de Ferro Bruto', 30), ('Miner05', 'Minério de Ouro Bruto', 8),
('Builder06', 'Pedra Lapidada', 64),
('Explorer07', 'Linha', 6), ('Explorer07', 'Peixe Cru', 5),
('Farmer09', 'Trigo', 40), ('Farmer09', 'Batata', 25), ('Farmer09', 'Carne Crua', 10);

INSERT INTO jogador_coloca_bloco (jogador, bloco, quantidade) VALUES
('Steve01', 'Madeira', 45), ('Steve01', 'Terra', 12),
('Alex02', 'Areia', 20), ('Alex02', 'Vidro', 16), ('Alex02', 'Madeira', 30),
('Notch03', 'Diamante', 64), ('Notch03', 'Obsidiana', 14), ('Notch03', 'Vidro', 32), ('Notch03', 'Pedra', 100),
('Notch03', 'Madeira', 50),
('Herobrine04', 'Obsidiana', 40), ('Herobrine04', 'Pedra', 64),
('Miner05', 'Pedra', 128), ('Miner05', 'Baú', 2), ('Miner05', 'Terra', 30),
('Builder06', 'Pedra', 320), ('Builder06', 'Madeira', 210), ('Builder06', 'Vidro', 64), ('Builder06', 'Terra', 40),
('Explorer07', 'Baú', 1), ('Explorer07', 'Madeira', 8),
('Warrior08', 'Obsidiana', 10),
('Farmer09', 'Terra', 90),
('Enchanter10', 'Baú', 3), ('Enchanter10', 'Obsidiana', 4), ('Enchanter10', 'Vidro', 6);

INSERT INTO mob_dropa_item (mob, item, quantidade_maxima) VALUES
('Zumbi', 'Lingote de Ferro', 1), ('Zumbi', 'Batata', 1),
('Esqueleto', 'Arco', 1),
('Aranha', 'Linha', 2),
('Bruxa', 'Graveto', 6),
('Vaca', 'Carne Crua', 3), ('Porco', 'Carne Crua', 3), ('Ovelha', 'Carne Crua', 2),
('Gato', 'Linha', 2),
('Piglin', 'Lingote de Ouro', 1);
