# Primeiros passos no tracker

Guia contextual e opcional para aprender o fluxo básico sem um tour de modais. Aparece no Dashboard depois que a conta cria ou importa seu primeiro personagem. Usuários que já tinham personagens não recebem o guia automaticamente.

Os três passos são reconhecidos a partir dos registros salvos em qualquer personagem da própria conta:

1. **Personagem:** cadastro ou importação confirmada.
2. **Progresso:** hunt confirmada, importação confirmada ou registros de Bestiary/Bosstiary, incluindo Echo e Mastery manuais.
3. **Objetivo:** favorito de criatura/boss, weekly task, Paw and Fur ativa, meta diária/semanal, quest em andamento/concluída, cosmético desejado ou plano de equipamento.

Abrir uma tela não conclui passos. O guia oferece registro de hunt ou preenchimento manual e, depois, uma ação para escolher um objetivo. Essa ação abre o Bestiary com uma indicação de como usar a estrela. O dashboard evita duplicar o botão de registrar hunt quando essa ação já está no guia.

O X oculta as orientações. Em **Configurações → Orientações iniciais**, elas podem ser reativadas enquanto houver passos pendentes. A preferência pertence à conta e vale nos demais dispositivos. Quando os passos terminam, o servidor valida e registra a conclusão; remover dados depois não faz o guia reaparecer. Depois de concluído, **Rever guia** nas configurações abre uma consulta temporária dos atalhos, sem reiniciar a conclusão nem mudar sua revisão. O guia não modifica kills, metas, privacidade, desafios ou badges.

A primeira criação de personagem abre o Dashboard diretamente após salvar. Personagens adicionais continuam no fluxo de gestão e não trocam o personagem ativo automaticamente.

## Implementação e validação

Estado privado em `GET /online/onboarding`. Ações `start`, `dismiss` e `complete` em `PATCH /online/onboarding`, com revisão, sem campos de progresso fornecidos pelo cliente. A confirmação de conclusão verifica os dados atuais; uma sessão antiga não sobrescreve uma ocultação mais recente. Leituras não criam preferências. O cadastro/importação do primeiro personagem ativa o registro na mesma transação; falhas e prévias não ativam o guia.

O estado não contém nomes, IDs de personagens ou dados de outros usuários. A exclusão de conta também remove essa preferência. O modelo usa a mesma inicialização e proteção do esquema privado do serviço online. A versão offline não exibe o guia.

Testes da API cobrem propriedade, primeira criação/importação, progresso real, concorrência, conclusão persistente e exclusão de conta. O teste integrado `scripts/check_platform_ux.mjs` executa um usuário fictício novo: cadastro, abrir/cancelar formulário, falha de ocultação, ocultar/recarregar/restaurar, registrar hunt, escolher favorito e verificar a conclusão após recarregar. As demais telas continuam cobertas pelo teste geral de UI/UX.

![Guia de primeiros passos em tela estreita e tema escuro, com dados fictícios](ui-review/getting-started-mobile-dark.png)
