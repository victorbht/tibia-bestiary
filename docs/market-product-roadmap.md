# Mercado: painel de ativos e evolução comercial

## Entregue nesta etapa

Lista de todos os ativos com ofertas aferidas na fonte escolhida, separados por item e mundo. Busca, ordenação, paginação, sprites, compra, venda, mudanças entre observações, datas e sinalização de registros antigos. Links para análise e nova cotação preservam item e mundo. TC, Gold Token e Silver Token continuam como referências. A tabela reutiliza o levantamento já existente, sem consultar cada item separadamente.

As cotações são contribuições com data e autoria; não são preços ao vivo nem transações executadas. Compra representa o que compradores oferecem; venda, o que vendedores pedem. Não se misturam preços de mundos diferentes em uma cotação. Ausência de volume ou preço não vira zero. Datas de observações não implicam variação diária.

## Proposta de premium — ainda não implementada

Manter consulta básica, contribuições e identificação de atualidade acessíveis. Avaliar premium por ferramentas de análise: alertas personalizados de preço/spread, painéis salvos, comparações históricas avançadas e rankings de farm com metodologia e cobertura explícitas. Funcionalidades existentes continuam disponíveis nesta entrega.

Antes de cobrar: validar demanda e qualidade/cobertura das informações, definir benefícios e limites, depois criar permissões verificadas no servidor, assinatura e cobrança, cancelamento e tratamento idempotente de eventos de pagamento. Não criar paywall só no frontend. Não há cobrança, assinatura ou promessa de atualização automática ativa nesta etapa.

## Backlog reservado para o Mercado Premium — 13/12/2026

Decisão do usuário: reservar as funções abaixo para uma versão premium futura. Status: planejamento; não implementar ou ativar cobrança nesta etapa. As funções atuais do Mercado permanecem disponíveis.

- [ ] Lista pessoal de ativos favoritos por item e mundo, vinculada à conta do usuário.
- [ ] Metas de compra: “quero comprar até X”, comparando com a oferta de venda registrada naquele mundo.
- [ ] Metas de venda: “quero vender a partir de Y”, comparando com a oferta de compra registrada naquele mundo.
- [ ] Destaque visual dos preços-alvo atingidos, com preço observado, mundo, origem e data/hora da verificação.
- [ ] Acompanhamento da atualidade de cada cotação na lista personalizada; cotação antiga não deve parecer um alvo confirmado agora.
- [ ] Alertas e notificações no PWA para preços-alvo, com autorização do usuário, controle de repetição e opção de desativar.
- [ ] Radar de farm personalizado, relacionando preços recentes dos itens às criaturas que os dropam e às hunts cadastradas. Distinguir valor potencial de loot de profit medido, sem presumir taxas de drop ou kills/h ausentes.

Ordem sugerida: favoritos e metas → destaques e acompanhamento → notificações → radar de farm. Alertas dependem de novas cotações válidas; coleta automática, definição dos planos e cobrança têm etapas próprias.

## Coleta automática — etapa futura

Primeiro escolher e validar uma fonte de dados e um método de coleta; a entrega atual não pressupõe uma API de market disponível nem executa um bot. Manter adaptadores separados da análise e do formulário manual. Cada observação precisa identificar mundo, item canônico, origem, horário observado, horário recebido e lados de compra/venda. Preservar histórico, autoria das contribuições manuais e referências pessoais privadas.

Ingestão futura deve validar limites e ofertas cruzadas, evitar duplicatas, registrar falhas e cobertura, aplicar fila/cache e permitir auditoria. Diferenciar ofertas anunciadas de vendas executadas. Dados atrasados não podem aparecer como ao vivo. Volumes e profundidade só poderão ser exibidos se a fonte realmente os fornecer.

## Referência em moeda real — estudo futuro

Uma eventual equivalência deve declarar a cotação da TC, mundo, data, unidade, fonte da taxa monetária e custos considerados. Não representa valor de resgate garantido nem lucro líquido. Conversão monetária e bot não fazem parte desta entrega.

## Refinamento do painel — 13/12/2026

O painel de ativos usa um mundo selecionado por vez, sem repetir o mundo em cada linha. Selecioná-lo também atualiza o contexto da análise do ativo. A faixa e as oportunidades entre mundos mantêm suas identificações para não misturar servidores.

Atalhos: Recentes (observação mais nova primeiro), Variações (percentual em módulo), Altas e Baixas. Filtros adicionais: lado compra/venda, percentual mínimo, última hora/6h/24h/7 dias e atualidade da cotação. O período usa observed_at; não transforma variação entre observações em variação diária. Percentuais sem base comparável ficam ao final da ordenação e não passam pelo filtro percentual mínimo. A tabela de desktop vira cards no mobile, preservando ações e paginação.

## Qualidade das cotações — conferência de preços

Entregue: aviso de preço atípico na criação e edição, com referência mediana, contagem, data e confirmação explícita. A checagem ocorre também no servidor. Critérios e limites em [Conferência de preço atípico](market-price-review.md).

Entregue na rodada de qualidade: reporte por versão com revisão administrativa, exclusão/restauração pública auditada e cobertura dos itens de coleta por mundo, incluindo contribuições manuais e do sistema. Painel recolhido por padrão e fluxos responsivos. Origem e horários são mostrados sem expor dados locais do coletor. Essas funções permanecem separadas do backlog premium.

## Investigação do coletor — 13/12/2026

A documentação da API Tibia Market foi validada e foi criado um diagnóstico somente leitura para TC, Gold Token e Silver Token. O teste real encontrou dados antigos em Yubra (31/08/2026), apesar do HTTP 200; a coleta contínua ainda depende de definir uma fonte atual ou infraestrutura própria. Detalhes e alternativas em [Investigação de fontes](market-source-investigation.md). Não houve importação ou ativação de bot nesta etapa.

## Protótipo de leitura de capturas — 13/12/2026

O leitor macOS foi calibrado com capturas reais de TC, Gold Token e Silver Token em Deslumbra. Gera prévia HTML/JSON com valores e evidências, sem importação ou interação com o jogo. Mundo é informado pelo usuário e horário do nome do arquivo exige conferência. Documentação: [Protótipo de capturas](../scripts/market_capture/README.md). Próxima etapa é a integração da prévia revisável ao Mercado online.

## Envio de capturas por API — 13/12/2026

Implementados endpoints autenticados de validação e gravação em lote e um uploader local sem interface web. Recebem o JSON do protótipo, preservam a origem da captura e deduplicam por conta/imagem. Revisão de preços atípicos e confirmação são feitas por parâmetros explícitos da API. Documentação: [API de capturas](market-capture-api.md).

## Coletor impessoal — 13/12/2026

Capturas do sistema agora usam credenciais próprias, limitadas por mundo e revogáveis, e tabelas separadas dos personagens. Aparecem no Mercado comunitário como Coletor do sistema, sem badges pessoais. O comando de pasta une OCR e API, mantendo revisão de leituras incertas e de preços atípicos. Não foi provisionada credencial de produção nem automatizada a interação com o jogo. [Operação e autenticação](market-capture-api.md).

## Consultas locais assistidas — 13/12/2026

Protótipo macOS `scripts/market_capture/client.py`: calibração de Search e primeira linha de Items, consulta de lista limitada, confirmação local do item, capturas com timestamp e relatório de tempos. Interrompe ao perder o foco, mudar janela, atingir duração ou detectar seleção incorreta; possui parada pelo operador e trava contra controladores simultâneos. Pasta vinculada a mundo/fuso e integrada ao leitor por arquivos completos. Não foi executado no cliente real. API/preços continuam calibrados em TC/GT/ST; materiais, vínculo automático com fila e envio contínuo têm etapas próprias. Não inclui anti-inatividade, login, transações ou garantia de não detecção.

## Privacidade e envio automático das coletas — implementados

- [x] Cotações do coletor impessoal usam janelas alinhadas de 10 minutos para os horários de observação e criação, incluindo atualização dos registros anteriores do sistema.
- [x] A precisão reduzida cobre API comunitária, gráficos, detalhes, exportações, variações e referências de preço atípico; os dados incluem a identificação de horário aproximado.
- [x] Contribuições manuais preservam o horário exato. A política depende da origem da cotação, não de o usuário ser administrador ou membro.
- [x] A autoria pública permanece “Coletor do sistema”, sem personagem, arquivos ou hashes da captura. Evidências exatas ficam apenas no fluxo local e transitoriamente na validação da ingestão.
- [x] Credencial administrativa limitada por mundo, expiração/revogação e configuração local no Chaves do macOS.
- [x] Envio automático das leituras válidas com deduplicação local/servidor, recuperação de falhas transitórias e revisão de preços atípicos.
- [x] A opção 2 do atalho une consulta e envio depois da configuração; a opção 6 acompanha e envia imagens continuamente.
- [ ] Avaliar publicação comunitária em lotes com janelas regulares, além do arredondamento já implementado.

A configuração inicial da máquina e a criação de uma credencial de produção exigem ação do administrador autenticado; a implementação não cria chaves de produção automaticamente. Detalhes em [API de capturas](market-capture-api.md) e [Operação local](../scripts/market_capture/README.md).
