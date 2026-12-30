# Histórico de hunts: cartões compactos

A lista apresenta somente local, período, duração, kills válidas, XP e profit. Ícones identificam os indicadores; profit negativo mantém sinal e cor de perda. Valores ausentes aparecem como indisponíveis, sem serem convertidos para zero. O filtro e o botão de atualizar dividem a mesma faixa. A paginação usa setas no celular para caber em duas linhas. O botão de detalhes mantém área de toque de pelo menos 44 px. No celular ele usa uma seta com nome acessível.

Cada cartão inclui até três retratos das espécies com mais kills naquela sessão. O indicador +N representa outras espécies distintas, não uma quantidade de kills. Contagens repetidas da mesma espécie são somadas antes da ordenação; empates usam nome normalizado para manter uma ordem estável. Linhas com zero kills não participam. Bosses podem aparecer no grupo, com seu sprite de catálogo. Imagens ausentes ou que falham têm um ícone alternativo. Nomes e contagens ficam disponíveis para leitores de tela e no título dos retratos.

A resposta paginada inclui top_creatures e additional_creatures, calculados a partir das linhas já analisadas da página e dos catálogos já carregados. Não são buscados detalhes individuais nem fornecedores externos para montar os cartões. O teste verifica que a quantidade de consultas SQL é igual para páginas com uma ou várias hunts. Dados, filtros, comparação por local e paginação permanecem nos endpoints existentes.

As métricas secundárias continuam na aba Resumo dos detalhes: kills totais, criaturas reconhecidas, criaturas fora do catálogo, kills/h, kills válidas/h, Raw XP/h, loot, supplies, itens e moedas. A ação Remover do progresso fica no bloco Gerenciar hunt dessa aba e chama a mesma operação anterior.

O código do registro de hunt, a prévia, os campos de quantidade e o serviço de importação permanecem idênticos. A verificação local compara suas impressões digitais antes e depois desta alteração.

## Validação

- Compilação e testes de frontend.
- Testes de destaques, agrupamento de espécies, empate, +N, imagens de catálogo e privacidade.
- Suíte de backend.
- Navegação com API real e banco descartável: cartões em 320 px e desktop, nos dois temas, valores grandes, profit negativo, três retratos e +3.
- A checagem visual abre os detalhes e remove uma sessão fictícia pelo local novo da ação, preservando a sessão original do cenário.
