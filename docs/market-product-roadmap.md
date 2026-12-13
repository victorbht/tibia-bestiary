# Mercado: painel de ativos e evolução comercial

## Entregue nesta etapa

Lista de todos os ativos com ofertas aferidas na fonte escolhida, separados por item e mundo. Busca, ordenação, paginação, sprites, compra, venda, mudanças entre observações, datas e sinalização de registros antigos. Links para análise e nova cotação preservam item e mundo. TC, Gold Token e Silver Token continuam como referências. A tabela reutiliza o levantamento já existente, sem consultar cada item separadamente.

As cotações são contribuições com data e autoria; não são preços ao vivo nem transações executadas. Compra representa o que compradores oferecem; venda, o que vendedores pedem. Não se misturam preços de mundos diferentes em uma cotação. Ausência de volume ou preço não vira zero. Datas de observações não implicam variação diária.

## Proposta de premium — ainda não implementada

Manter consulta básica, contribuições e identificação de atualidade acessíveis. Avaliar premium por ferramentas de análise: alertas personalizados de preço/spread, painéis salvos, comparações históricas avançadas e rankings de farm com metodologia e cobertura explícitas. Funcionalidades existentes continuam disponíveis nesta entrega.

Antes de cobrar: validar demanda e qualidade/cobertura das informações, definir benefícios e limites, depois criar permissões verificadas no servidor, assinatura e cobrança, cancelamento e tratamento idempotente de eventos de pagamento. Não criar paywall só no frontend. Não há cobrança, assinatura ou promessa de atualização automática ativa nesta etapa.

## Coleta automática — etapa futura

Primeiro escolher e validar uma fonte de dados e um método de coleta; a entrega atual não pressupõe uma API de market disponível nem executa um bot. Manter adaptadores separados da análise e do formulário manual. Cada observação precisa identificar mundo, item canônico, origem, horário observado, horário recebido e lados de compra/venda. Preservar histórico, autoria das contribuições manuais e referências pessoais privadas.

Ingestão futura deve validar limites e ofertas cruzadas, evitar duplicatas, registrar falhas e cobertura, aplicar fila/cache e permitir auditoria. Diferenciar ofertas anunciadas de vendas executadas. Dados atrasados não podem aparecer como ao vivo. Volumes e profundidade só poderão ser exibidos se a fonte realmente os fornecer.

## Referência em moeda real — estudo futuro

Uma eventual equivalência deve declarar a cotação da TC, mundo, data, unidade, fonte da taxa monetária e custos considerados. Não representa valor de resgate garantido nem lucro líquido. Conversão monetária e bot não fazem parte desta entrega.

## Refinamento do painel — 13/12/2026

O painel de ativos usa um mundo selecionado por vez, sem repetir o mundo em cada linha. Selecioná-lo também atualiza o contexto da análise do ativo. A faixa e as oportunidades entre mundos mantêm suas identificações para não misturar servidores.

Atalhos: Recentes (observação mais nova primeiro), Variações (percentual em módulo), Altas e Baixas. Filtros adicionais: lado compra/venda, percentual mínimo, última hora/6h/24h/7 dias e atualidade da cotação. O período usa observed_at; não transforma variação entre observações em variação diária. Percentuais sem base comparável ficam ao final da ordenação e não passam pelo filtro percentual mínimo. A tabela de desktop vira cards no mobile, preservando ações e paginação.
