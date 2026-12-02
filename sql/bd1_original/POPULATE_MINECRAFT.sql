INSERT INTO EFEITO (Nome, Nível, Tempo_de_Efeito, Tipo_de_efeito) VALUES
('Velocidade', 1, 200, 'Positivo'),
('Lentidão', 2, 200, 'Negativo'),
('Força', 3, 300, 'Positivo'),
('Fraqueza', 4, 300, 'Negativo'),
('Regeneração', 5, 150, 'Positivo'),
('Veneno', 6, 100, 'Negativo'),
('Fome', 7, 250, 'Negativo'),
('Saturação', 8, 50, 'Positivo'),
('Invisibilidade', 9, 400, 'Positivo'),
('Resistência', 10, 350, 'Positivo');


INSERT INTO INVENTÁRIO (id_inventário, Número_de_Slots, Classe_Inventário) VALUES
(1, 36, 'Jogador'),
(2, 36, 'Jogador'),
(3, 36, 'Jogador'),
(4, 36, 'Jogador'),
(5, 36, 'Jogador'),
(6, 36, 'Jogador'),
(7, 36, 'Jogador'),
(8, 36, 'Jogador'),
(9, 36, 'Jogador'),
(10, 36, 'Jogador'),
(11, 27, 'Baú'),
(12, 54, 'Baú Grande'),
(13, 27, 'Baú'),
(14, 54, 'Baú Grande'),
(15, 27, 'Baú');



INSERT INTO JOGADOR (Nickname, Vida, Dano_Base, Fome, Experiência, Fôlego, Armadura, Hitbox, Velocidade, Pulo, Quantidade, Inventário, Efeito, Nível) VALUES
('Steve01', 20, 4, 20, 0, 300, 0, 2, 100, 1, 1, 1, 'Velocidade', 1),
('Alex02', 20, 4, 18, 150, 300, 4, 2, 100, 1, 1, 2, 'Lentidão', 2),
('Notch03', 20, 5, 20, 9999, 300, 20, 2, 120, 1, 1, 3, 'Força', 3),
('Herobrine04', 20, 6, 15, 500, 250, 10, 2, 90, 1, 1, 4, 'Fraqueza', 4),
('Miner05', 20, 3, 12, 80, 300, 6, 2, 100, 1, 1, 5, 'Regeneração', 5),
('Builder06', 18, 3, 20, 40, 300, 2, 2, 100, 1, 1, 6, 'Veneno', 6),
('Explorer07', 20, 4, 10, 220, 280, 8, 2, 110, 1, 1, 7, 'Fome', 7),
('Warrior08', 20, 8, 20, 600, 300, 18, 2, 95, 1, 1, 8, 'Saturação', 8),
('Farmer09', 20, 2, 20, 30, 300, 0, 2, 100, 1, 1, 9, 'Invisibilidade', 9),
('Enchanter10', 20, 4, 17, 999, 300, 12, 2, 100, 1, 1, 10, 'Resistência', 10);


INSERT INTO TIPO_MOB (Nome, Vida, Dano_Base, Fôlego, Hitbox, Velocidade, Pulo, XP_Dropável, Raio_de_detecção, Prociável, Armadura, Item_Carregável, Classe_Mob, Efeito, Nível) VALUES
('Zumbi', 20, 3, 300, 2, 95, 1, 5, 16, true, 2, 1, 'Hostil', 'Velocidade', 1),
('Esqueleto', 20, 4, 300, 2, 100, 1, 5, 16, true, 0, 1, 'Hostil', 'Lentidão', 2),
('Creeper', 20, 0, 300, 2, 90, 1, 5, 16, false, 0, 0, 'Hostil', 'Força', 3),
('Aranha', 16, 2, 300, 2, 110, 2, 5, 16, true, 0, 0, 'Hostil', 'Fraqueza', 4),
('Bruxa', 26, 3, 300, 2, 100, 1, 5, 16, true, 0, 1, 'Hostil', 'Regeneração', 5),
('Vaca', 10, 0, 300, 2, 90, 1, 3, 10, false, 0, 0, 'Pacífico', 'Veneno', 6),
('Porco', 10, 0, 300, 2, 90, 1, 3, 10, false, 0, 0, 'Pacífico', 'Fome', 7),
('Ovelha', 8, 0, 300, 2, 90, 1, 3, 10, false, 0, 0, 'Pacífico', 'Saturação', 8),
('Cavalo', 15, 0, 300, 2, 140, 2, 3, 10, false, 0, 0, 'Pacífico', 'Invisibilidade', 9),
('Gato', 10, 2, 300, 1, 120, 1, 3, 10, false, 0, 0, 'Pacífico', 'Resistência', 10),
('Enderman', 40, 7, 300, 3, 100, 3, 5, 64, true, 0, 1, 'Neutro', 'Velocidade', 1),
('Lobo', 8, 4, 300, 2, 110, 2, 3, 16, false, 0, 0, 'Neutro', 'Lentidão', 2),
('Piglin', 20, 5, 300, 2, 100, 1, 5, 16, true, 4, 1, 'Neutro', 'Força', 3),
('Abelha', 10, 2, 300, 1, 90, 1, 3, 8, false, 0, 0, 'Neutro', 'Fraqueza', 4),
('Panda', 20, 0, 300, 2, 80, 1, 5, 10, false, 0, 0, 'Neutro', 'Regeneração', 5);


INSERT INTO MUNDO (Save, Seed, Nome, Dificuldade, Permitir_comandos, Tipo, Modo, Gerar_baú_bônus, Gerar_estruturas, Experimentos, Pacote_de_Dados, Jogador) VALUES
('save_steve01', 123456, 'Mundo de Steve', 'Normal', true, 'Padrão', 'Sobrevivência', false, true, false, 'Vanilla', 'Steve01'),
('save_alex02', 234567, 'Reino de Alex', 'Difícil', false, 'Grande Bioma', 'Sobrevivência', true, true, false, 'Vanilla', 'Alex02'),
('save_notch03', 345678, 'Terra de Notch', 'Fácil', true, 'Padrão', 'Criativo', false, true, true, 'Vanilla', 'Notch03'),
('save_herobrine04', 456789, 'Sombra de Herobrine', 'Difícil', false, 'Amplificado', 'Sobrevivência', false, true, false, 'Vanilla', 'Herobrine04'),
('save_miner05', 567890, 'Mina do Miner', 'Normal', false, 'Padrão', 'Sobrevivência', false, false, false, 'Vanilla', 'Miner05'),
('save_builder06', 678901, 'Cidade do Builder', 'Pacífico', true, 'Padrão', 'Criativo', false, true, false, 'Vanilla', 'Builder06'),
('save_explorer07', 789012, 'Expedição Explorer', 'Normal', false, 'Padrão', 'Sobrevivência', true, true, false, 'Vanilla', 'Explorer07'),
('save_warrior08', 890123, 'Arena do Warrior', 'Difícil', true, 'Padrão', 'Sobrevivência Hardcore', false, true, false, 'Vanilla', 'Warrior08'),
('save_farmer09', 901234, 'Fazenda do Farmer', 'Fácil', false, 'Padrão', 'Sobrevivência', false, false, false, 'Vanilla', 'Farmer09'),
('save_enchanter10', 112233, 'Torre do Enchanter', 'Normal', false, 'Padrão', 'Sobrevivência', false, true, true, 'Vanilla', 'Enchanter10');


INSERT INTO DIMENSÃO (Nome, Aparência_Visual, Pode_dormir, Mundo) VALUES
('OW_Steve', 'Verde e Azul', true, 'save_steve01'),
('OW_Alex', 'Deserto e Selva', true, 'save_alex02'),
('OW_Notch', 'Planície Infinita', true, 'save_notch03'),
('OW_Herobrine', 'Sombrio', false, 'save_herobrine04'),
('OW_Miner', 'Montanhoso', true, 'save_miner05'),
('OW_Builder', 'Urbano', true, 'save_builder06'),
('OW_Explorer', 'Selvagem', true, 'save_explorer07'),
('OW_Warrior', 'Árido', true, 'save_warrior08'),
('OW_Farmer', 'Fértil', true, 'save_farmer09'),
('OW_Enchanter', 'Místico', true, 'save_enchanter10');


INSERT INTO TIPO_BIOMA (Nome, Altitude_Média, Temperatura, Tipo_de_Precipitação, Cor_da_Folhagem, Cor_da_água, Dimensão) VALUES
('Floresta', 70, 15, 'Chuva', 'Verde', 'Azul', 'OW_Steve'),
('Deserto', 65, 35, 'Nenhuma', 'Amarelo', 'Turquesa', 'OW_Alex'),
('Planície', 68, 20, 'Chuva', 'Verde Claro', 'Azul', 'OW_Notch'),
('Caverna Escura', 20, 10, 'Nenhuma', 'Cinza', 'Preto', 'OW_Herobrine'),
('Montanha', 120, 5, 'Neve', 'Verde Escuro', 'Azul Claro', 'OW_Miner'),
('Savana', 70, 28, 'Nenhuma', 'Amarelo Claro', 'Azul', 'OW_Builder'),
('Selva', 75, 25, 'Chuva', 'Verde Vívido', 'Azul Esverdeado', 'OW_Explorer'),
('Praia', 64, 22, 'Chuva', 'Verde', 'Azul Turquesa', 'OW_Warrior'),
('Pântano', 62, 18, 'Chuva', 'Verde Oliva', 'Marrom', 'OW_Farmer'),
('Colinas', 90, 12, 'Neve', 'Verde', 'Azul', 'OW_Enchanter');


INSERT INTO TIPO_ITEM (Nome, Dano_Base, Área_de_Ataque, Repulsão, Pilha_Máxima, Raridade, Quantidade, Efeito_Nome, Nível, Nickname) VALUES
('Velocidade', 0, 0, 0, 1, 'Incomum', 1, 'Velocidade', 1, 'Steve01'),
('Lentidão', 0, 0, 0, 1, 'Comum', 1, 'Lentidão', 2, 'Alex02'),
('Força', 0, 0, 0, 1, 'Raro', 1, 'Força', 3, 'Notch03'),
('Fraqueza', 0, 0, 0, 1, 'Comum', 1, 'Fraqueza', 4, 'Herobrine04'),
('Regeneração', 0, 0, 0, 1, 'Raro', 1, 'Regeneração', 5, 'Miner05'),
('Veneno', 0, 0, 0, 1, 'Incomum', 1, 'Veneno', 6, 'Builder06'),
('Fome', 0, 0, 0, 1, 'Comum', 1, 'Fome', 7, 'Explorer07'),
('Saturação', 0, 0, 0, 1, 'Raro', 1, 'Saturação', 8, 'Warrior08'),
('Invisibilidade', 0, 0, 0, 1, 'Épico', 1, 'Invisibilidade', 9, 'Farmer09'),
('Resistência', 0, 0, 0, 1, 'Épico', 1, 'Resistência', 10, 'Enchanter10');


INSERT INTO SLOT_INVENTÁRIO (Número_Slot, Inventário, Quantidade, Mostrar_Durabilidade_atual, Item) VALUES
(0, 1, 1, 0, 'Velocidade'),
(0, 2, 1, 0, 'Lentidão'),
(0, 3, 1, 0, 'Força'),
(0, 4, 1, 0, 'Fraqueza'),
(0, 5, 1, 0, 'Regeneração'),
(0, 6, 1, 0, 'Veneno'),
(0, 7, 1, 0, 'Fome'),
(0, 8, 1, 0, 'Saturação'),
(0, 9, 1, 0, 'Invisibilidade'),
(0, 10, 1, 0, 'Resistência');


INSERT INTO TIPO_BLOCO (Nome, Durabilidade, Condição_de_Quebra, Hitbox, Dropável, Interagível, Quebrável, Coletável, Número_Slot, Inventário) VALUES
('Pedra', 50, 1, 1, true, false, true, true, 0, 1),
('Terra', 10, 0, 1, true, false, true, true, 0, 2),
('Madeira', 30, 1, 1, true, false, true, true, 0, 3),
('Areia', 5, 0, 1, true, false, true, true, 0, 4),
('Minério de Ferro', 60, 2, 1, true, false, true, true, 0, 5),
('Minério de Ouro', 60, 2, 1, true, false, true, true, 0, 6),
('Diamante', 100, 3, 1, true, false, true, true, 0, 7),
('Obsidiana', 500, 4, 1, true, false, true, true, 0, 8),
('Vidro', 5, 0, 1, true, true, true, true, 0, 9),
('Baú', 50, 1, 1, true, true, true, true, 0, 10);


INSERT INTO RECEITA_CRAFTING (Receita, Tipo_de_Crafting, Tempo_para_o_Crafting) VALUES
('Receita_Picareta_Pedra', 'Bancada', 5),
('Receita_Espada_Ferro', 'Bancada', 5),
('Receita_Ferro_Lingote', 'Fornalha', 10),
('Receita_Tocha', 'Bancada', 3),
('Receita_Baú', 'Bancada', 4),
('Receita_Vidro', 'Fornalha', 15),
('Receita_Armadura_Ferro', 'Bancada', 6),
('Receita_Arco', 'Bancada', 8),
('Receita_Pao', 'Fornalha', 12),
('Receita_Placa_Madeira', 'Bancada', 2);


INSERT INTO DOMESTICAÇÃO_MOB (Data_Domesticação, Name_Tag, Coordenadas, Jogador, Mob) VALUES
('2024-01-05', 'Mimosa', 100, 'Farmer09', 'Vaca'),
('2024-01-06', 'Bacon', 101, 'Farmer09', 'Porco'),
('2024-01-07', 'Fofinha', 102, 'Builder06', 'Ovelha'),
('2024-01-08', 'Trovão', 103, 'Explorer07', 'Cavalo'),
('2024-01-09', 'Miau', 104, 'Steve01', 'Gato'),
('2024-02-01', 'Rex', 105, 'Warrior08', 'Lobo'),
('2024-02-02', 'Zumbido', 106, 'Farmer09', 'Abelha'),
('2024-02-03', 'Pandinha', 107, 'Miner05', 'Panda'),
('2024-02-04', NULL, 108, 'Notch03', 'Piglin'),
('2024-02-05', NULL, 109, 'Alex02', 'Enderman');


INSERT INTO TIPO_MOB_PACÍFICO (Nome, Domesticável, Comportamento_de_Fuga, Montável, Data_Domesticação) VALUES
('Vaca', true, true, false, '2024-01-05'),
('Porco', true, true, false, '2024-01-06'),
('Ovelha', true, true, false, '2024-01-07'),
('Cavalo', true, true, true, '2024-01-08'),
('Gato', true, true, false, '2024-01-09');


INSERT INTO TIPO_MOB_HOSTIL (Nome, Sensibilidade_ao_Sol, Spawn_no_escuro, Barra_de_Vida_Visível, É_Boss) VALUES
('Zumbi', true, true, false, false),
('Esqueleto', true, true, false, false),
('Creeper', false, true, false, false),
('Aranha', false, true, false, false),
('Bruxa', false, true, false, false);


INSERT INTO TIPO_MOB_NEUTRO (Nome, Sofreu_Ataque, Domesticável, Data_Domesticação) VALUES
('Enderman', false, false, '2024-02-05'),
('Lobo', true, true, '2024-02-01'),
('Piglin', false, false, '2024-02-04'),
('Abelha', false, false, '2024-02-02'),
('Panda', false, false, '2024-02-03');


INSERT INTO TIPO_ESTRUTURA (Nome, Variante, Extensão, Bioma) VALUES
('Vila', 'Planície', 50, 'Planície'),
('Vila', 'Deserto', 45, 'Deserto'),
('Vila', 'Savana', 48, 'Savana'),
('Templo', 'Deserto', 20, 'Deserto'),
('Templo', 'Selva', 25, 'Selva'),
('Mansão', 'Floresta', 80, 'Floresta'),
('Fortaleza', 'Caverna Escura', 100, 'Caverna Escura'),
('Iglu', 'Montanha', 10, 'Montanha'),
('Naufrágio', 'Praia', 15, 'Praia'),
('Cabana_Pantano', 'Pântano', 12, 'Pântano');


INSERT INTO ENTIDADE_DINÂMICA (Nome, Data_de_Criação, Quebrável, Hitbox, Item) VALUES
('Item_Dropado_1', '2024-03-01', true, 1, 'Velocidade'),
('Item_Dropado_2', '2024-03-02', true, 1, 'Lentidão'),
('Item_Dropado_3', '2024-03-03', true, 1, 'Força'),
('Item_Dropado_4', '2024-03-04', true, 1, 'Fraqueza'),
('Item_Dropado_5', '2024-03-05', true, 1, 'Regeneração'),
('Item_Dropado_6', '2024-03-06', true, 1, 'Veneno'),
('Item_Dropado_7', '2024-03-07', true, 1, 'Fome'),
('Item_Dropado_8', '2024-03-08', true, 1, 'Saturação'),
('Item_Dropado_9', '2024-03-09', true, 1, 'Invisibilidade'),
('Item_Dropado_10', '2024-03-10', true, 1, 'Resistência');


INSERT INTO TIPO_ITEM_CONSUMÍVEL (Nome, Lançável, Fome_recuperada) VALUES
('Velocidade', true, NULL),
('Regeneração', true, NULL),
('Fome', false, 6),
('Saturação', false, 8),
('Resistência', true, NULL);


INSERT INTO TIPO_ITEM_DESGASTÁVEL (Nome, Durabilidade, Equipável, Encantamento) VALUES
('Lentidão', 250, true, 'Eficiência I'),
('Força', 1561, true, 'Afiação II'),
('Fraqueza', 100, false, NULL),
('Veneno', 200, true, 'Proteção I'),
('Invisibilidade', 64, false, NULL);


INSERT INTO INVENTÁRIO_JOGADOR (id_inventário, Slot_hotbar_selecionado) VALUES
(1, 0),
(2, 1),
(3, 2),
(4, 3),
(5, 4);


INSERT INTO INVENTÁRIO_BAÚ (Tipo_Baú, Expansível, Coordenadas_Baú, Dimensão, Nome) VALUES
(11, false, 200, 'Overworld', 'OW_Steve'),
(12, true, 201, 'Overworld', 'OW_Alex'),
(13, false, 202, 'Overworld', 'OW_Notch'),
(14, true, 203, 'Overworld', 'OW_Herobrine'),
(15, false, 204, 'Overworld', 'OW_Miner');


INSERT INTO ITEM_CLASSE (Classe_Item, Nome) VALUES
('Poção', 'Velocidade'),
('Poção', 'Lentidão'),
('Poção', 'Força'),
('Alimento', 'Fome'),
('Alimento', 'Saturação'),
('Poção', 'Resistência');


INSERT INTO CRAFTING_ITEM (Posição_Slot, Item, Receita, Quantidade) VALUES
(1, 'Velocidade', 'Receita_Picareta_Pedra', 3),
(2, 'Lentidão', 'Receita_Picareta_Pedra', 2),
(1, 'Força', 'Receita_Espada_Ferro', 1),
(1, 'Fraqueza', 'Receita_Ferro_Lingote', 4),
(1, 'Regeneração', 'Receita_Tocha', 1),
(2, 'Veneno', 'Receita_Baú', 2);


INSERT INTO DIMENSÃO_PORTAL (Dimensão, Tipo_do_Portal, Coordenadas) VALUES
('OW_Steve', 'Portal do Nether', 300),
('OW_Alex', 'Portal do End', 301),
('OW_Notch', 'Portal do Nether', 302),
('OW_Herobrine', 'Portal do End', 303),
('OW_Miner', 'Portal do Nether', 304);


INSERT INTO GERAÇÃO_MOB_DIMENSÃO (Mob, Dimensão, Taxa_de_Spawn) VALUES
('Zumbi', 'OW_Steve', 10),
('Esqueleto', 'OW_Alex', 8),
('Creeper', 'OW_Notch', 5),
('Enderman', 'OW_Herobrine', 15),
('Vaca', 'OW_Miner', 20);


INSERT INTO GERAÇãO_BLOCO_BIOMA (Bioma, Bloco, Taxa_de_Geração) VALUES
('Floresta', 'Madeira', 100),
('Deserto', 'Areia', 90),
('Planície', 'Terra', 80),
('Montanha', 'Minério de Ferro', 30),
('Caverna Escura', 'Diamante', 20);


INSERT INTO GERAÇÃO_MOB_BIOMA (Mob, Bioma, Taxa_de_Spawn) VALUES
('Zumbi', 'Floresta', 25),
('Esqueleto', 'Caverna Escura', 20),
('Creeper', 'Montanha', 15),
('Vaca', 'Planície', 30),
('Aranha', 'Caverna Escura', 10);