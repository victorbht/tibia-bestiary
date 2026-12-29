# Gráficos compactos do Dashboard

O Dashboard mantém o banner e o progresso geral do Bestiary e apresenta dois resumos gráficos:

- Charm Points: composição do total, dividida em pontos base e Echo calculados pelo servidor. A quantidade de Wardens é uma informação separada; não há multiplicação por uma recompensa fixa. Total zero não desenha um círculo preenchido, e partes ausentes/inconsistentes ficam não confirmadas.
- Kills válidas na semana: sete posições de segunda a domingo no fuso solicitado, com destaque para hoje, consulta por toque/foco e dias futuros sem previsão de kills. A data é a da importação, como no histórico e na evolução; o gráfico não representa XP nem kills totais.

A meta diária foi integrada ao rodapé da semana. Animus e Boss Points continuam em atalhos compactos. Os cards antigos de Charm/Echo/Animus/Boss Points, o grande círculo diário e o atalho separado de evolução foram substituídos. No celular, Minha jornada e compartilhar ocupam o canto do banner, liberando fileiras de conteúdo; desktop mantém os atalhos anteriores. A fonte atual é preservada.

## Dados semanais

`GET /characters/{id}/hunt-analyser/weekly-kills` é somente leitura e usa a autorização existente do personagem. Consulta hunts apenas da semana até o dia atual, sem enriquecer loot, buscar itens externos ou reconstruir todas as alterações de progresso. Para hunts modernas, o ledger fornece o saldo anterior por criatura. Para legadas, há uma busca em lote no diário das espécies relevantes. O cap é por criatura/hunt e não inclui excedentes nem bosses.

Contagens sem baseline não são inventadas: a resposta informa subtotal conhecido e cobertura parcial, inclusive quando o subtotal conhecido é zero. A série é atualizada após mudanças no Dashboard, troca de personagem, repetição manual de uma falha e virada da data local, inclusive ao retornar à aba em outro dia. Respostas atrasadas não substituem o personagem atual. Nenhuma tabela, contador, cotação ou regra de importação é alterada.

## Validação

- API: autorização, isolamento por personagem, fuso e meia-noite local, mudança de ano, DST, dias futuros, limites da criatura, linhas repetidas, ledger/jornal legado, cobertura parcial, importação diferencial e undo.
- Desempenho: duas consultas de leitura na agregação de hunts modernas; a quantidade não cresce por hunt. Semana vazia não carrega o catálogo.
- Frontend: composição exata e estados zero/desconhecido; sete dias, dias futuros, teclado/toque, falha/repetição, troca de personagem, temas e larguras de 320 a 1366 pixels.
- Fluxo completo: dados semanais reais de um banco sintético após uma importação, meta diária acessível e Dashboard mobile dentro do limite de altura existente.

## Alternância e comparação semanal

O mesmo gráfico alterna entre **Kills válidas**, **XP** (XP Gain total, com os bônus do relatório, não Raw XP) e **Profit** (Balance do Hunt Analyser; na ausência deste campo, Loot menos Supplies). São usados todos os registros do personagem, mesmo sem spot associado. Não há recotação de itens por preços do Market.

A consulta retorna a semana atual e o intervalo equivalente da semana anterior, de segunda-feira até o mesmo dia **e horário local** da consulta. A comparação usa a data de importação, inclusive quando a hunt ocorreu antes. Pedidos históricos com `day` mantêm o fechamento do dia completo. Fuso, virada de ano e mudanças de horário de verão respeitam o calendário local. Não há distribuição de kills, XP ou profit por tempo nem alteração das importações. Relatórios diferenciais e reversões usam os registros efetivos já existentes.

Setas mostram a direção da diferença; a porcentagem usa `(atual − anterior) / |anterior|`. Uma melhora de −100 gp para 100 gp resulta em +200%. Com anterior igual a zero, mostramos a diferença absoluta, sem porcentagem infinita; sem hunts anteriores, informamos que não há histórico naquele intervalo. Uma contagem parcial em qualquer semana impede a comparação. XP/profit ausentes aparecem como desconhecidos; totais com algumas hunts conhecidas ficam parciais. Uma semana vazia é zero confirmado. O Profit admite barras negativas e uma linha zero, com cor e sinal textual para não depender apenas da cor.

A troca de métrica não dispara novas consultas nem adiciona cards. Usa um seletor compacto com teclado e toque; a meta diária continua vinculada às kills válidas, independentemente da métrica exibida. Os detalhes existentes continuam acessíveis pela seta. Nenhuma biblioteca adicional, tabela ou migração é necessária.

## Enquadramento e movimento dos círculos

Os valores centrais de Bestiary e Charm Points usam o mesmo espaço interno em SVG, preservando a fonte atual. Número e legenda têm eixos e linhas definidos; a largura real do texto é medida na fonte carregada e reduzida somente quando excede a área segura. Percentuais como 11,5% e 100%, e totais extensos com separadores, ficam integralmente dentro da roda sem abreviação. A medição é atualizada após carregamento da fonte. Os rótulos acessíveis continuam informando os números exatos.

O preenchimento dura aproximadamente 900 ms na primeira entrada visível de cada gráfico/personagem durante a página aberta. Base e Echo preenchem em sequência, respeitando suas proporções reais. A entrada aguarda a visibilidade; voltar ao Dashboard não repete a animação, e atualizar dados aplica o novo resultado sem reiniciá-la. Zero ou distribuição desconhecida não criam preenchimento. Com movimento reduzido, o resultado final aparece imediatamente; ativar essa preferência durante a animação também a interrompe. Não há contagem numérica animada, rotação contínua, alteração de dados ou informação armazenada no navegador para essa animação.

## Comemoração por conclusão

Ao salvar uma atualização manual ou confirmar a importação de uma hunt, o servidor deriva as conclusões reais do mesmo diário transacional já usado para desfazer alterações. A resposta inclui os pontos de conclusão e o total antes/depois, sem nova tabela ou alteração das regras de recompensa. Não há detecção por reload, login, prévia, progresso já completo ou rollback. Bosses só comemoram o terceiro estágio e somam apenas os Boss Points ainda não conquistados; não recebem Charm Points.

Uma janela compacta mostra personagem, sprites, nomes e recompensas. Várias criaturas do mesmo catálogo são agrupadas; Bestiary e Bosstiary seguem em fila. O contador rola do total anterior ao total confirmado em cerca de um segundo, incluindo a explicação de outros avanços/ajustes da mesma atualização (por exemplo Echo). O leitor de tela recebe uma única mensagem estática com o resultado final. Com movimento reduzido, o total aparece sem transição nem partículas. A janela aguarda o fechamento de modais, não compete com badges, pode ser fechada por Escape ou pelo botão e desaparece após sete segundos sem interação. Passar o mouse ou focar pausa o encerramento. As badges aguardam essa janela. Eventos repetidos são ignorados durante a sessão; os dados de outro personagem nunca são somados ao personagem atual.

## Resumo diário e ligação com o histórico

Ativar uma barra (toque, clique, Enter ou Espaço) abre um resumo compacto com kills válidas, XP Gain total, profit e número de importações daquele dia. Focar a barra continua atualizando a legenda sem abrir um modal. O resumo reutiliza a mesma resposta, distingue zero/desconhecido/parcial e informa o horário de corte de hoje. Dias futuros ficam desabilitados; sem hunts, o atalho para o histórico fica desabilitado.

Cada dia não futuro agora inclui `since` e `until` explícitos, calculados pelo servidor no fuso solicitado e convertidos para UTC. São os limites locais do dia, com `until` limitado ao mesmo instante usado no gráfico. Isso preserva dias de 23/25 horas em mudanças de horário de verão e evita estimar dias por somas de 24 horas no navegador. A consulta ao histórico usa exatamente esse intervalo semiaberto e todos os spots, inclusive hunts sem associação. Não há novas consultas para abrir o resumo nem gravações.

O foco do histórico aceita um retorno ao Dashboard para intervalos diários, mantendo a compatibilidade dos links semanais por spot. Validação impede troca de personagem, períodos invertidos ou sem fuso. O estado do foco fica na entrada do histórico do navegador; Voltar/Avançar restaura o filtro. A métrica e o dia selecionados ficam no estado de página em memória, separado por personagem, e a restauração de rolagem existente é reaproveitada. Nenhum rascunho, credencial ou novo dado vai para a URL. Ao voltar, o resumo permanece fechado e o gráfico retoma o contexto.
