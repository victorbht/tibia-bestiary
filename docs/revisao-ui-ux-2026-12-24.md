# Revisão geral de UI/UX — 24/12/2026

Objetivo: simplificar a plataforma para que o jogador reconheça onde está, qual personagem está usando e qual ação pode realizar. Manter a identidade verde do tracker, usar ícones e gráficos como apoio à leitura e apresentar detalhes somente quando necessários.

Esta avaliação combina inspeção heurística com execução automatizada da interface real e da API, usando personagens fictícios em um banco temporário. Não é uma pesquisa com jogadores nem uma certificação de acessibilidade. Nenhuma hunt, credencial ou ficha de produção foi utilizada nos testes ou nas evidências.

## Problemas encontrados e correções

| Prioridade | Problema observado | Mudança aplicada |
| --- | --- | --- |
| Alta | No mobile, o cabeçalho escondia a localização e destacava apenas o nome do personagem. | Título da página sempre visível, personagem em contexto separado, ações distintas para trocar personagem e abrir a conta. |
| Alta | Estados de páginas anteriores podiam impedir a abertura de Configurações ou outra seção. | Um mesmo procedimento limpa os estados das páginas, usado pelo menu e pelos atalhos entre ferramentas. Modais preservam o contexto de origem. |
| Alta | Prévia, entrada e confirmação da hunt disputavam a mesma tela longa. | Duas etapas: dados e conferência. Abas Criaturas, Itens e Resumo; confirmação fixa com o destinatário no texto do botão. |
| Alta | Troca de destinatário podia gerar dúvida sobre a quem pertencia a prévia. | Relatório preservado; prévia e ajustes reiniciados. É necessário gerar outra conferência para o novo personagem. Testado sem aplicação de dados ao destinatário apenas consultado. |
| Alta | Modais não mantinham o foco, e cabeçalho/ações podiam ficar fora da área visível. | Componente nativo compartilhado, conteúdo com rolagem própria, título e fechamento visíveis, retorno do foco e suporte a modais empilhados. Escritas em andamento bloqueiam o fechamento. |
| Alta | Comparativo comunitário alargava uma página de 390 px para 556 px. | Correção dos limites do grid e conversão das linhas comparativas em cards no mobile. Informações continuam disponíveis, com tabela no desktop. |
| Média | Funções frequentes estavam escondidas nas categorias. | Acesso direto a Minha jornada, Bestiary, Bosstiary, histórico, Mercado e comunidade. Busca mantém todas as funções autorizadas; categorias restantes têm rótulos distintos. |
| Média | Dashboard repetia cabeçalho, entrada de conta e botão de hunt, além de cards muito altos. | Uma barra de contexto, ação principal única no resumo, atalhos visuais e cards mais compactos. Compartilhamento permanece acessível. |
| Média | Filtros ocupavam grande parte da primeira tela dos catálogos. | Busca e estado visíveis; filtros adicionais e ordenação recolhidos, com contador e ação de limpeza. Progresso detalhado do Bosstiary passa a ser expansível. |
| Média | Primeiro cadastro abria uma lista vazia antes do formulário. | Sem personagens, Criar personagem abre diretamente o formulário. Importar progresso permanece disponível na tela inicial. |
| Média | Um perfil com apenas um personagem exigia abrir uma segunda tela para escolhê-lo. | A conta com um único personagem abre esse perfil diretamente; contas com vários personagens mantêm a seleção. |
| Média | Cards de badges privados repetiam explicações e áreas vazias no comparativo. | Quando ambos não compartilham badges, aparece uma única informação compacta. As permissões de perfil, skills e equipamentos permanecem verificadas no servidor. |
| Média | Sugestão de local interrompia automaticamente a conferência da hunt. | Sugestões continuam disponíveis em Ver sugestões, sem exigir fechar outro modal para concluir o registro. |
| Média | Celebrações podiam vencer o tempo de exibição atrás de um modal ou interceptar seu Esc. | Badges aguardam o fechamento das janelas e só então iniciam o tempo da comemoração. |
| Média | Controles administrativos tinham comportamento diferente dos demais modais; uma janela carregada sob demanda podia perder seu primeiro acionamento. | Coletores e confirmação de descarte usam o componente compartilhado. O pequeno componente de coletores fica pronto para receber o comando. Convites continuam disponíveis ao administrador. |
| Média | Uma consulta de membros bloqueava o fechamento da conta como se fosse uma gravação. | Carregamento de leitura separado do estado de escrita; controles de alteração aguardam a consulta, mas a janela pode ser fechada. |
| Média | Falha HTML/502 no carregamento da conta podia produzir mensagem técnica ou espera sem limite. | A camada online reutiliza o cliente com tempo máximo, recuperação limitada de leituras e mensagens legíveis. Gravações não são repetidas automaticamente. |
| Baixa | Upload alternativo da hunt não tinha um alvo de teclado perceptível. | Campo de arquivo acessível, rótulo próprio e indicador de foco no controle. |

## Fluxos conferidos

- Entrada e recuperação de acesso em tela estreita; retorno ao login e alternância de visibilidade da senha.
- Primeiro acesso sem personagens: abertura direta do cadastro.
- Dashboard, personagem principal, menu recolhido/expandido e atalhos frequentes.
- Bestiary e Bosstiary: busca, estado, filtros adicionais, limpeza e restrição de sincronização administrativa.
- Quests e acessos: filtro compatível com o nível e navegação sem rolagem horizontal da página.
- Equipamentos: abertura no contexto do personagem e limites do modal no mobile.
- Hunt: texto, prévia, edição de kills, troca de destinatário, abas, registro e atalho para o histórico correto.
- Mercado: cobertura, troca para Configurações sem seção sobreposta e tema salvo.
- Comunidade: conta com um único personagem, perfil, comparação e ausência de skills/equipamentos privados de outro usuário.
- Administrador: convites e coletores continuam acessíveis; nenhuma credencial foi criada e nenhum convite foi enviado pelo teste.
- Recuperação: resposta 502 não JSON mostra uma mensagem compreensível e a ação de recarregar.
- Modais: foco inicial, Esc na janela superior, retorno de foco, bloqueio durante escrita, cabeçalho e ação visíveis, celebração adiada.

Larguras exercitadas: 390, 640 e 1.366 px, com temas claro e escuro. Os testes são executados em Chromium. A validação não equivale a testar todos os dispositivos físicos, leitores de tela ou toda a combinação possível de filtros.

## Evidências e critérios

O dashboard da amostra passou de aproximadamente 1.636 para cerca de 1.250 px de conteúdo em 390 px de largura. Essa medida ilustra a densidade do cenário fictício; não é um benchmark geral, e o conteúdo dinâmico muda a altura. O estado dos boostados também pode variar durante uma consulta.

- [Dashboard no mobile](ui-review/dashboard-mobile-dark.png)
- [Dashboard no desktop](ui-review/dashboard-desktop-dark.png)
- [Conferência de hunt](ui-review/hunt-review-mobile-dark.png)

Os cenários completos podem ser repetidos com `node scripts/check_platform_ux.mjs`. A API de teste usa SQLite temporário, sobrescreve a configuração do banco antes dos imports e só escuta em localhost. O diretório do teste é removido ao final. `node scripts/check_dialog_shell.mjs` verifica isoladamente a interação dos modais e das celebrações.

O CI passa a executar os fluxos. Em falhas, tenta anexar capturas de dados sintéticos por sete dias quando houver cota disponível; essa coleta de diagnóstico é opcional e não altera o resultado dos testes nem exige recursos pagos. As capturas de referência desta revisão estão incluídas na documentação. O histórico de produção, a privacidade dos personagens e as regras de cálculo não foram migrados nem substituídos nesta revisão.

## Próxima validação com usuários

A arquitetura de navegação ainda possui muitos estados locais na página principal; a centralização aplicada reduz inconsistências, mas uma migração futura para rotas declarativas merece uma etapa própria, incluindo Voltar/Avançar do navegador e links para todas as páginas. Não alterar essa arquitetura de uma só vez junto de mudanças nas regras de dados.

Validar com jogadores novos, jogadores com vários personagens e membros comuns quais rótulos procuram primeiro, se reconhecem o destinatário da hunt e se conseguem retomar uma tarefa sem instruções externas. Priorizar achados desse uso real antes de acrescentar mais informação ao dashboard. Repetir os fluxos em Safari/PWA e com leitores de tela como parte da próxima rodada.
