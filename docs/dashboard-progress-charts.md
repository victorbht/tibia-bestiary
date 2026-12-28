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
