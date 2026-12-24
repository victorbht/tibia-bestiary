# Roteiro de revisão do Tibia Tracker: experiência do usuário

**Primeira execução concluída em 24/12/2026:** [avaliação, correções e evidências](revisao-ui-ux-2026-12-24.md). O roteiro abaixo permanece como critério para as próximas rodadas.

Solicitação do usuário em 24/12/2026: a próxima revisão do projeto deve incluir uma avaliação explícita de UI/UX, centrada na experiência de quem usa o sistema. Este roteiro complementa a revisão técnica; não representa uma pesquisa já realizada com jogadores.

**Cenários a executar**

- Primeiro acesso: entender o produto, criar ou importar um personagem e identificar o main e o personagem ativo.
- Registrar uma hunt: selecionar o destino, conferir kills e loot, corrigir a prévia, confirmar e encontrar a sessão no histórico.
- Retomar o jogo: abrir Minha jornada, entender o objetivo principal e alcançar a próxima ação sem procurar em vários menus.
- Planejar: partir de criatura, quest, boss ou cosmético, reconhecer acesso/nível pendentes e distinguir custo conhecido de estimativa incompleta.
- Equipamentos: clicar em um slot, reconhecer compatibilidade, comparar um upgrade e preservar o conjunto ativo.
- Mercado: selecionar mundo e item, registrar ou corrigir cotação, distinguir compra/venda, preço antigo e ausência de oferta.
- Comunidade: abrir perfil, identificar o personagem, comparar e entender exatamente o que está público ou privado.
- Falhas: recuperar uma área quebrada ou uma consulta demorada sem repetir uma importação; distinguir carregamento de servidor indisponível.
- Recuperação: reconhecer a diferença entre exportação de personagem e backup operacional, compreender prévias e evitar sobrescritas acidentais.

**Perfis de avaliação**

Jogador novo no tracker; usuário recorrente; jogador com vários personagens; low level; jogador de maior nível; contribuidor do Mercado; membro comum e administrador. Os menus e permissões devem corresponder ao papel real, sem mostrar controles administrativos a membros.

**Dispositivos e acessibilidade**

Executar os cenários em celular estreito, desktop, PWA, tema claro e escuro. Conferir contraste real, leitura sem depender de cor, rótulos de ícones, foco visível, navegação por teclado, fechamento de modais por Escape, retorno de foco, zoom e telas sem rolagem horizontal desnecessária. Imagens ausentes devem ter alternativa visual; animações devem respeitar preferência de movimento reduzido.

**O que registrar**

Para cada cenário: tarefa pretendida, caminho percorrido, quantidade de etapas, pontos de dúvida, erros, tempo aproximado até a conclusão, esforço de rolagem e possibilidade de recuperação. Separar observação em teste de hipótese do avaliador. Não registrar senhas, tokens, conteúdo de hunts ou fichas privadas nas evidências compartilhadas.

Classificar os achados por impacto, frequência e esforço. Priorizar bloqueios de tarefa e erros de personagem/dados antes de detalhes decorativos. Avaliar textos, hierarquia, consistência, estados vazios, confirmações e feedback, além da aparência.

**Entrega da próxima revisão**

Lista curta dos principais problemas com telas e evidências; proposta de correção; critérios verificáveis; comparação antes/depois dos fluxos prioritários. Sugerir entrevistas ou testes com jogadores reais quando possível, sem tratar a avaliação automatizada como substituto do uso real.


**Verificação focada nesta rodada — Mercado**

Realizada com dados sintéticos e testes automatizados: painel de qualidade inicia recolhido e sem consulta de rede; seleção do mundo orienta a cobertura; ausências de oferta têm texto próprio; reportar abre um formulário curto; administração só aparece para o papel autorizado. Verificar layout a 390px e desktop, temas claro/escuro, teclado, Escape e feedback de gravação. Nenhum dado privado foi usado como evidência. Essa conferência focada não substitui a próxima revisão geral nem testes com jogadores reais.
