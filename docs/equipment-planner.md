# Equipamentos e planejamento de hunts

Primeira etapa: conjuntos por personagem, sprites, atributos do Look conferidos pelo usuário, Arm e Def separados, proteção percentual multiplicativa. A consulta sob demanda de ataques dos mobs do respawn sugere elementos e imbuements candidatos, sem inferir ataque a partir de resistências ou frequência a partir de dano máximo.

Próxima etapa acordada: recomendar peças específicas em duas visões, melhor proteção possível e custo-benefício. Deve respeitar nível, vocação, disponibilidade e orçamento; admitir preços de market por mundo informados pelo usuário, com data e origem, sem assumir cotação ao vivo. Comparar ganho marginal de proteção por investimento, informar o conjunto de referência e itens sem preço; não classificar set incompleto como ótimo. Considerar slots de imbuement, restrições e custos por hora separadamente do custo de aquisição. Antes disso é necessário um catálogo verificável de atributos e requisitos dos equipamentos.

Proteção exibida nesta etapa: 100 × [1 − produto(1 − proteção_i / 100)], por elemento e só entre itens ativos conferidos. Resultado teórico, sem reproduzir arredondamentos internos do cliente. Defesa não vira redução percentual nem soma de Def de arma e escudo. Imbuements, mitigação, mantra, buffs, Wheel, gems e prey não entram no resumo natural.

Referências: manual oficial de combate https://www.tibia.com/gameguides/?section=combat&subtopic=manual ; demonstração do cálculo percentual https://www.tibiaqa.com/87/how-is-elemental-and-physical-damage-reduction-protection-calculated ; dados de ataques consultados no serviço TibiaData/TibiaWiki já utilizado pelo tracker, campos Max Damage explicitamente confirmados.
