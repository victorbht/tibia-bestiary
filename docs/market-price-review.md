# Conferência de preço atípico

A criação e a edição de cotações verificam alterações extremas de compra e venda separadamente. A referência é a mediana dos últimos cinco valores positivos disponíveis, dentre até 50 observações recentes do mesmo item canônico e mundo, nos 30 dias anteriores à data observada da cotação candidata. Não usa registros posteriores à data candidata, itens de outros mundos ou referências pessoais de loot. Considera histórico da conta e contribuições publicadas; não consulta registros privados de outros usuários.

O aviso aparece quando o valor candidato é pelo menos três vezes a mediana, ou no máximo um terço dela. Zero informado pode disparar queda de 100%; zeros anteriores não fornecem base de comparação. Sem histórico comparável não se inventa referência. Uma única observação pode gerar aviso, com a contagem explicitamente mostrada. Trata-se de uma heurística de digitação, não de certificação do preço ou bloqueio de flutuação real.

POST /characters/{id}/market/observations/check valida o mesmo formulário, verifica propriedade na edição e não grava dados. Recebe observation_id opcional para excluir a própria cotação. Retorna apenas referências agregadas, contagem e datas, sem nomes de personagens privados, owner_id ou referência pessoal. Compra e venda inalteradas na edição, no mesmo item e mundo, não geram nova confirmação.

POST e PUT de observations repetem a checagem dentro da transação e retornam 409 quando há alerta sem confirm_unusual=true. O campo exige booleano estrito e não dispensa validação de limites, fuso, data futura ou ofertas cruzadas. A autorização de escrita permanece por personagem e proprietário. Aplicações desatualizadas recebem uma mensagem de conferência, não salvam o valor silenciosamente.

O editor mostra a referência e o valor digitado antes da confirmação explícita. A aprovação está vinculada ao conteúdo do formulário: mudar item, mundo, valores, data ou compartilhamento invalida a conferência. A interface desabilita o formulário enquanto verifica e salva. Corrigir valores mantém o editor aberto e leva o foco ao campo alertado. A verificação não grava uma cotação, não pontua badges e não publica dados.

Cotações pessoais permanecem preservadas. A etapa de qualidade comunitária acrescenta reportes, revisão administrativa e cobertura, conforme descrito abaixo.


## Qualidade comunitária e cobertura

No Mercado, abra **Qualidade e cobertura**, recolhido inicialmente. Selecione o mundo e filtre os itens de coleta por grupo (TC/GT/ST, imbuements, scrolls e weekly tasks) e atualidade. O denominador é esse catálogo de coleta, não todos os itens do jogo. Consultas de até 24 horas são recentes; consultas antigas e itens sem registro são apresentados separadamente. Uma ausência explícita de ofertas conta como consulta e nunca gera preço zero. Um lado não informado em contribuição manual continua desconhecido.

O botão **Reportar** no histórico comunitário, nos preços por mundo ou no painel de qualidade recebe motivo e comentário opcional. Um reporte por conta e versão, com limite de vinte novos reportes em 24 horas; repetir a mesma requisição retorna o reporte existente. Reportar não muda a visibilidade do preço e não concede conquistas.

Administradores encontram **Revisar reportes** no painel de qualidade. Podem manter/restaurar ou excluir aquela versão da consulta pública, com justificativa e controle de revisão. O histórico pessoal não é alterado. Decisões são acrescentadas a uma trilha independente do autor do reporte. Reportes referentes a versões modificadas ou registros removidos podem ser encerrados sem afetar a cotação atual. Todos os reportes da mesma versão recebem a mesma decisão.

Exclusões são aplicadas antes do ranking público, portanto uma referência anterior válida pode reaparecer. A exclusão alcança histórico, gráficos e referências comunitárias que usam o feed, além das contagens de contribuição. Preços pessoais continuam disponíveis ao seu proprietário. Corrigir preço, mundo ou horário altera a versão; o registro corrigido pode voltar à comunidade e ser conferido novamente.

A identificação de versão depende apenas de campos já públicos. Nenhum hash de captura, caminho local ou identificador de coletor integra o reporte. Horários do sistema continuam em janelas de dez minutos; contribuições manuais permanecem exatas. Na exclusão de conta, os reportes do usuário são apagados e sua identidade é removida das decisões, mantendo regras de moderação independentes para não restaurar preços incorretos.

Limites: consulta não garante que a oferta continue disponível, que tenha volume suficiente ou que seja o melhor preço global. A cobertura indica observações registradas, não coleta ao vivo nem confirmação de negociação realizada.
