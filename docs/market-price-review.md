# Conferência de preço atípico

A criação e a edição de cotações verificam alterações extremas de compra e venda separadamente. A referência é a mediana dos últimos cinco valores positivos disponíveis, dentre até 50 observações recentes do mesmo item canônico e mundo, nos 30 dias anteriores à data observada da cotação candidata. Não usa registros posteriores à data candidata, itens de outros mundos ou referências pessoais de loot. Considera histórico da conta e contribuições publicadas; não consulta registros privados de outros usuários.

O aviso aparece quando o valor candidato é pelo menos três vezes a mediana, ou no máximo um terço dela. Zero informado pode disparar queda de 100%; zeros anteriores não fornecem base de comparação. Sem histórico comparável não se inventa referência. Uma única observação pode gerar aviso, com a contagem explicitamente mostrada. Trata-se de uma heurística de digitação, não de certificação do preço ou bloqueio de flutuação real.

POST /characters/{id}/market/observations/check valida o mesmo formulário, verifica propriedade na edição e não grava dados. Recebe observation_id opcional para excluir a própria cotação. Retorna apenas referências agregadas, contagem e datas, sem nomes de personagens privados, owner_id ou referência pessoal. Compra e venda inalteradas na edição, no mesmo item e mundo, não geram nova confirmação.

POST e PUT de observations repetem a checagem dentro da transação e retornam 409 quando há alerta sem confirm_unusual=true. O campo exige booleano estrito e não dispensa validação de limites, fuso, data futura ou ofertas cruzadas. A autorização de escrita permanece por personagem e proprietário. Aplicações desatualizadas recebem uma mensagem de conferência, não salvam o valor silenciosamente.

O editor mostra a referência e o valor digitado antes da confirmação explícita. A aprovação está vinculada ao conteúdo do formulário: mudar item, mundo, valores, data ou compartilhamento invalida a conferência. A interface desabilita o formulário enquanto verifica e salva. Corrigir valores mantém o editor aberto e leva o foco ao campo alertado. A verificação não grava uma cotação, não pontua badges e não publica dados.

Cotações já existentes não são apagadas ou alteradas nesta entrega. Ainda não há reports/moderação de preços nem indicador de cobertura: são etapas posteriores do planejamento de qualidade do Mercado.
