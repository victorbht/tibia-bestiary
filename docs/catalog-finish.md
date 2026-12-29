# Acabamento de Bestiary e Bosstiary

Revisão de apresentação, sem novas regras de progresso, filtros ou operações nos personagens.

- A lista do Bestiary se reorganiza em cards em telas de até 650px. Nome, conquistas e progresso ficam acima dos totais e do botão de edição, sem rolagem lateral interna.
- Sprites, barras, números tabulares, botões de objetivo e edição seguem dimensões consistentes. Áreas de toque dos controles principais têm pelo menos 44px.
- Alternância Lista/Ícones e paginação usam o mesmo agrupamento nos dois catálogos. Preferências, ordenação e filtros existentes são preservados.
- O nome do boss continua abrindo seus detalhes. O botão redundante de detalhes da tabela foi removido; o lápis abre o mesmo formulário de atualização. Os limites de cada estágio continuam disponíveis no detalhe do boss.
- Visão em ícones mantém títulos, estado, barras e recompensa alinhados, com rodapés estáveis. O estado vazio da lista recebe orientação equivalente à grade.
- Paleta clara de pergaminho/bronze acompanha o Dashboard, preservando a fonte e os tokens do tema escuro.
- O retorno pelo histórico aguarda a página de destino e acompanha seu assentamento por até três segundos. Roda do mouse, toque, ponteiro ou teclado cancelam a restauração, preservando a intenção do usuário. Evita salvar posições intermediárias causadas por cards ainda carregando.

Validação com personagens sintéticos: listas e ícones em 320px, desktop e tema escuro; formulários e filtros existentes; montagem de produção; testes JavaScript. O teste de retorno ao Dashboard inclui atraso de referência e verifica que rolar manualmente cancela a restauração.
