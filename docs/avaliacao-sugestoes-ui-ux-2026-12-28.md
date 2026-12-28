# Avaliação das sugestões de UI/UX — 28/12/2026

Materiais avaliados: `MELHORIAS-UI-UX.md` e `melhorias-ui-v3.patch`, recebidos em Downloads. Comparação com a versão `c529606` do tracker.

## Parecer

Aproveitar as otimizações e a direção de simplificação, mas incorporar em mudanças pequenas e verificáveis. Não aplicar o patch inteiro como uma nova camada global de aparência. A prioridade de produto é tornar o conteúdo encontrável e a navegação previsível; elementos temáticos entram depois.

Esta foi uma avaliação: o patch foi aplicado somente a uma cópia temporária. Nenhum código do tracker original foi substituído e nada foi publicado.

## Prioridades de implementação

| Prioridade | Proposta | Recomendação para o tracker |
| --- | --- | --- |
| Alta | Encontrar conteúdos e compreender filtros | A busca de quests hoje exige simultaneamente categoria, nível, visualização e texto. Procurar Oramond dentro de Hunts pode retornar vazio. Permitir ampliar a busca, mostrar quais filtros ocultaram resultados e oferecer uma ação clara para removê-los. Usar links diretos para anunciar conteúdo novo. |
| Alta | Endereços próprios e botão Voltar | Expandir o tratamento de URLs para todas as páginas, mantendo os links já existentes de comunidade e mapa. Voltar deve preservar personagem, filtros e posição da lista. Separar rotas da interface das rotas da API. |
| Alta | Carregamento e imagens | Aproveitar WebP e divisão de código. Corrigir dependências compartilhadas e recuperação de falhas antes de generalizar o novo carregador. Medir a soma do código inicial, não apenas o arquivo chamado main. |
| Alta | Registro de hunt claro e seguro | Personagem destinatário sempre evidente; comparação visual do progresso anterior com o ganho previsto. Colar um analyser pode abrir uma prévia contextual, sem confirmar automaticamente nem interceptar a digitação em campos. |
| Média | Busca como paleta de comandos | Reaproveitar o catálogo de ações e permissões do menu. Acesso por botão visível e Cmd/Ctrl+K; telas e ações primeiro, criaturas e bosses depois. Preservar o foco e desativar atalhos de letra durante digitação e diálogos. |
| Média | Jornada e objetivos | Evoluir Minha jornada como central já existente. Organizar objetivos, weekly, quests e equipamentos por filtros, com atalhos às ferramentas especializadas. Evitar uma segunda central que duplique o conteúdo. |
| Média | Componentes e código por página | Extrair primeiro páginas e componentes reutilizados, sem reescrever tudo. O main.tsx tem 4.523 linhas. Botões, estados vazios e indicadores devem compartilhar regras de interação, foco e carregamento. |
| Média | Navegação mobile | Experimentar uma barra inferior curta para ações frequentes. Manter o menu sanduíche solicitado anteriormente. Se Registrar estiver na barra, evitar duplicá-lo como botão flutuante no mobile. |
| Baixa | Banners de cidades e decoração | Usar de forma discreta em Hoje em Tibia ou nos detalhes do Rashid. Não transformar o dashboard resumido em outra tela de informações extensas. |

## O que os testes comprovaram

A avaliação usou uma cópia em diretório temporário, dependências já disponíveis e banco descartável com personagens fictícios. A cópia foi construída com `npm run build`, incluindo a preparação local do OCR.

| Medida | Versão atual | Patch | Diferença |
| --- | ---: | ---: | ---: |
| JavaScript principal, sem compressão | 983.265 bytes | 792.525 bytes | −19,4% |
| Script de entrada e preloads declarados no HTML, sem compressão | 1.200.451 bytes | 1.009.813 bytes | −15,9% |
| Mesmos scripts, gzip local nível 9 | 379.591 bytes | 326.579 bytes | −14,0% |
| Atlas dos retratos | PNG: 3.233.008 bytes | WebP: 580.510 bytes | −82,0% |

Esses números medem arquivos, não tempo de carregamento percebido nem economia de toda a página. Os retratos são usados em perfis e cards; sua redução não significa que o dashboard inteiro carregue 82% mais rápido. O gráfico de dependências importa: partes comuns continuam sendo carregadas junto com a entrada.

Verificações concluídas:

- Aplicação limpa do patch sobre a cópia atual.
- Build completo de produção.
- Teste integrado de navegação, contexto do personagem, quests, equipamentos, Mercado, registro de hunt, histórico, comunidade, temas e telas estreitas/largas.
- Exportação PNG do card com avatar de vocação e cosmético após trocar o atlas para WebP.
- Verificação estática do build da PWA.
- Falha simulada no carregamento de uma tela, seguida de tentativa de recuperação.

A verificação de PWA não substitui um teste de atualização em aplicativo instalado. Não foram medidos celulares físicos, Safari, rede móvel limitada, métricas de campo ou testes de usabilidade com jogadores. O link externo da prévia no Claude não ficou acessível; o parecer visual considera o patch executado no tracker, não essa arte externa.

## Ajustes necessários no patch

### 1. Três carregamentos sob demanda são ineficazes

O próprio build informa que `CharacterEquipment`, `ItemCatalog` e `GettingStarted` também são importados de forma estática. Seus módulos não foram separados em arquivos próprios pelo carregamento proposto.

Exemplos no código atual:

- `ProtectionSummary` vive em `CharacterEquipment.tsx` e é reutilizado por outras telas.
- `GettingStartedPreference` é importado por `Preferences.tsx` a partir do mesmo módulo do guia.
- `ItemCatalog` fornece referências usadas por outros componentes.

Recomendação: extrair funções e componentes compartilhados antes de dividir as páginas. Não considerar uma tela otimizada apenas por trocar sua declaração para lazyPage.

### 2. Tentar novamente não reinicia o carregamento rejeitado

No teste isolado, a primeira tentativa falhou propositalmente e o carregador poderia ter sucesso na segunda chamada. Depois de clicar em Tentar abrir novamente, o contador permaneceu em uma chamada e a mensagem de falha continuou visível. React.lazy preserva a promessa rejeitada nessa instância.

A recarga completa continua sendo uma saída, mas não equivale a recuperação local. O novo carregador deve tratar a repetição e ter um limite de falha apropriado. A falha de um painel não deve tirar do usuário o restante da navegação. Equipamentos, por exemplo, é aberto fora do limite de recuperação específico do workspace.

### 3. O skeleton proposto perde contexto

O bloco vazio de 220 px informa pouco sobre a área em abertura. Preferir o carregamento com criatura que já existe no produto, com rótulo contextual e tamanho adequado. Validar também que a espera não desloque desnecessariamente o dashboard de contas que nem precisam do guia inicial.

### 4. O CSS global precisa ser incorporado aos padrões existentes

A nova folha altera todos os botões e campos, repete declarações de raio e transição e combina variáveis próprias com os tokens de tema existentes. Isso aumenta a dependência da ordem das folhas.

Há também uma mudança que não atinge o componente real: `.summary-counts strong` tenta aumentar números que o DashboardSummary renderiza com `<b>`.

Recomendação: incorporar cor de ação, foco, espaçamentos e formatos nos tokens/componentes adequados. Reservar verde/vermelho aos estados em que comunicam significado, especialmente no Mercado e no progresso. Dourado pode ser um bom destaque, sem tornar toda informação ativa da mesma cor.

### 5. Atalhos do dashboard não são apenas duplicação

Ocultá-los no desktop reduz conteúdo e o teste geral passou, mas isso não prova que deixaram de ser úteis. Eles também orientam usuários novos e ajudam quando o menu está recolhido. Validar descoberta e frequência de uso antes de removê-los em definitivo.

## Propostas que complementam o que já existe

- Primeiro uso, estados vazios, sprites, três estágios do Bestiary e uma jornada agregada já existem em parte. Revisar as lacunas, sem criar versões paralelas.
- Comparação de antes e ganho pode aproveitar HuntImpact e os dados da prévia, em vez de recalcular as regras no frontend.
- Desfazer é útil, mas já existem mecanismos de recuperação e remoção de hunt. Um atalho deve reutilizar as regras do servidor, verificar alterações posteriores e manter o histórico; não basta subtrair contagens visualmente.
- Barras de skills e equipamentos pertencem principalmente ao perfil e às páginas de planejamento. Não levar toda a ficha técnica novamente ao dashboard.
- Cor por vocação funciona como identidade do personagem. Não deve mudar o significado de erros, sucesso, compra, venda ou disponibilidade.

## Sequência recomendada

1. Melhorar a descoberta nas buscas e a explicação dos filtros.
2. Incorporar WebP e divisão de código, com recuperação de falhas e carregamento contextual.
3. Extrair páginas do main.tsx e ampliar URLs/Voltar, preservando os fluxos atuais.
4. Adicionar a paleta de comandos e melhorar a prévia da hunt.
5. Consolidar tokens visuais e testar uma navegação inferior mobile enxuta.
6. Acrescentar identidade temática e banners somente onde ajudarem a leitura.

## Critérios de aceite

- Uma busca por nome encontra ou explica por que um conteúdo ficou fora dos filtros.
- Voltar não troca o personagem nem apaga filtros ou formulários sem uma decisão do usuário.
- A importação mantém revisão, destinatário explícito e regras de sobreposição no servidor.
- Falha ao baixar uma tela permite recuperar ou navegar sem perder os dados já preenchidos.
- Temas claro/escuro, teclado, reduzir movimento e mobile continuam funcionais.
- Os ganhos de carregamento são medidos no conjunto inicial e testados com cache frio.

## Incorporação revisada

Implementado mantendo a fonte atual e as cores semânticas existentes:

- Busca de quests em todo o catálogo por padrão, escopo explícito e filtros removíveis. Limpar a busca restaura o alcance da lista sem alterar o progresso.
- URLs das páginas e detalhes de quests, compatibilidade com links de comunidade/mapa e Voltar do navegador. Filtros de quests, itens e histórico ficam na memória da sessão por personagem. A URL não muda o personagem nem contém relatórios ou credenciais.
- Componentes sob demanda com nova tentativa real após falha. Ícones, resumo de proteção e navegação de itens foram separados para que não puxem os componentes grandes antecipadamente. O guia inicial permanece disponível sem uma importação artificialmente adiada.
- Atlas de avatares em WebP fornecido no patch, sem mudar a arte ou a tipografia.
- Busca rápida com Ctrl/Command+K, atalhos fora de campos e colagem de Hunt Analyser apenas para revisão. Abrir um resultado não altera contagens.
- Barras de prévia com progresso anterior e avanço calculado pelo servidor, sem substituir as regras de sobreposição, edição ou confirmação do destinatário.
- Destaque das ações principais, foco visível e animações curtas respeitando redução de movimento. O stylesheet amplo do patch foi substituído por regras específicas.

Medição do build local revisado (tamanhos brutos, não tempo de rede): JavaScript inicial com preloads de 1.200.451 para 945.284 bytes, aproximadamente 21% menor; atlas de 3.233.008 para 580.510 bytes, aproximadamente 82% menor. O bundle principal ainda merece extração incremental; esta etapa não reescreve todas as páginas do main.tsx.

Validação: testes de busca e URLs; falha de importação seguida de recuperação; isolamento de filtros por personagem; navegador Voltar; cenários sintéticos completos em mobile/desktop e temas claro/escuro; importação revisada de hunt, equipamentos, mercado, privacidade, comparação, exportação PNG, diálogos e build PWA. Nenhum teste usa personagens ou gravações de produção.

Mantidos para avaliação posterior: banners decorativos e atalhos adicionais de desfazer que exigem as regras de recuperação do servidor.


## Navegação mobile

- Quatro destinos persistentes: Dashboard, Bestiary, Hunts e Comunidade. O centro registra uma hunt para o personagem atual; Hunts abre o histórico.
- O botão central substitui o botão flutuante no celular. Os atalhos repetidos do Dashboard ficam ocultos nessa largura, mantendo Minha jornada. O menu superior continua reunindo todas as ferramentas.
- A barra fica oculta e indisponível ao abrir o menu ou um modal. Fechar o registro de hunt retorna o foco ao acionador, com alternativa para o Dashboard ao mudar para desktop.
- Espaço inferior reservado nas páginas e nas notificações evita bloquear suas últimas ações. O layout usa os limites seguros da tela e mantém alvos de toque de pelo menos 44 pixels, inclusive em paisagem.
- Sem personagem, Hunts fica desabilitado e Registrar não aparece. A fonte, a seleção do personagem, os filtros e a navegação desktop são preservados.
- Conferência integrada com conta sintética: 320, 390, 640, 844 (paisagem), 1050, 1051 e 1366 pixels; temas claro/escuro; menu, diálogos, importação de hunt e estado vazio.
