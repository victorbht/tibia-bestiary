# Fluidez no registro de hunts

A preparação da prévia fazia duas consultas em sequência: `/preview` e, após um debounce de 300 ms, `/impact`. Ambas emitiam o evento de progresso salvo por serem POSTs, embora fossem somente leitura. Esse evento provocava consultas adicionais de badges, orientações e comparativos. Após o lançamento, os controles do comprovante ainda esperavam a atualização dos quatro resumos do personagem.

## Ajustes

- `/preview` inclui o impacto inicial calculado pelo mesmo serviço de projeção usado na confirmação. O endpoint separado continua disponível para recalcular quantidades editadas e para compatibilidade com respostas antigas.
- Consultas de prévia, impacto e prévia de transferência não emitem `tracker:progress-saved`. A confirmação continua emitindo o evento.
- O painel de resultado começa a ser carregado junto à preparação da prévia, evitando uma espera adicional pelo módulo ao confirmar.
- O resultado confirmado libera seus controles assim que o servidor termina a escrita. O Dashboard atualiza em segundo plano; falhas nessa atualização não são apresentadas como falha de importação.
- Uma trava imediata impede confirmações simultâneas. A confirmação continua recalculando e validando o avanço no servidor; o cliente não aplica a projeção como fonte definitiva.

## Verificação

A suíte de navegação usa API real e banco descartável com personagens fictícios. Verifica ausência de uma segunda consulta de impacto inicial, ausência de eventos de salvamento na prévia, recálculo após editar kills e um único lançamento. Retarda deliberadamente a atualização do Dashboard para verificar que o comprovante permanece utilizável. Os testes do serviço verificam que a prévia é somente leitura e coincide com o avanço efetivo, incluindo desafios, bosses e badges.

Não há alteração nas regras de sobreposição, loot, Paw and Fur ou escolha do destinatário. A latência do servidor e a extensão do relatório ainda influenciam a duração do processamento; não foi estabelecido um tempo máximo de resposta.
