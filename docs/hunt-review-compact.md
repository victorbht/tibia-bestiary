# Prévia e histórico de hunts: revisão visual compacta

## Organização

A prévia mantém o destinatário e o período no topo. O relógio exibido é o do relatório, sem presumir fuso horário para datas sem timezone. Uma faixa apresenta kills válidas, XP total e profit. Valores grandes podem aparecer abreviados; o valor completo permanece no nome acessível e nos detalhes.

As abas Criaturas, Itens e Resumo usam o mesmo comportamento de teclado, incluindo setas, Home e End. Em telas de até 360 px os contadores das abas são ocultos para preservar os nomes completos. A confirmação permanece no rodapé e identifica o destinatário.

As criaturas têm sprite do catálogo, nome, quantidade editável e uma barra compacta de avanço. O destaque é reservado às linhas que avançam o catálogo. Monstros sem correspondência e valores inválidos continuam identificados. O serviço inclui os metadados de imagem já cadastrados, tanto na prévia quanto no histórico, sem consultar fontes externas para cada criatura. Há um ícone de classe ou de boss como alternativa a imagens ausentes.

No histórico, o mesmo resumo e as mesmas abas tornam a abertura semelhante à conferência. Métricas detalhadas ficam em Resumo; associação de local e transferência ficam no bloco Gerenciar hunt. O botão Salvar de cada criatura só aparece após uma alteração, e as abas ficam bloqueadas durante operações em andamento.

## Validação

- Compilação e verificações de tipos.
- Suíte de backend incluindo a preservação dos sprites entre prévia e histórico.
- Navegação com API real e banco descartável: celular de 320 px, temas claro e escuro, linhas compactas, campos com área de toque de pelo menos 44 px, abas sem corte e confirmação visível.
- A suíte continua verificando seleção de destinatário, edição das kills, uma única confirmação, ausência do segundo cálculo inicial e resultado utilizável antes da atualização do Dashboard.

A alteração é de apresentação. As regras de importação, sobreposição, contagem, transferência e privacidade permanecem no servidor.

## Totais acumulados na prévia

A barra visual permanece limitada à meta de conclusão, mas a legenda mostra os valores reais: `anteriores + adicionadas = total acumulado`, inclusive acima da meta. A equação permanece visível durante o recálculo do impacto de uma edição. O campo da prévia é identificado como Da hunt para distinguir a quantidade adicionada do acumulado; ajustes manuais de progresso fora da importação continuam usando o total absoluto.

O teste de navegação verifica `105 + 1.000 = 1.105` para uma criatura cuja meta é 1.000, com a barra parada em 100%, e restaura a edição antes da confirmação.
