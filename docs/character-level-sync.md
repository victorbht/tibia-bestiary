# Atualização de level do personagem

Ao selecionar um personagem próprio, abrir seu perfil ou voltar à aba, o cliente envia POST `/characters/{id}/level-sync`. A consulta externa não bloqueia o carregamento do Dashboard. O perfil oferece **Atualizar agora** (`?force=true`) e informa a última confirmação ou o motivo de manter o valor salvo.

- Referência: [TibiaData v5](https://docs.tibiadata.com/), endpoint fixo `/v5/character/{name}`. Nome codificado na URL e identidade retornada conferida; somente um level inteiro válido é aceito. Não consulta skills ou progresso.
- Cache persistente por personagem em CharacterPlanning (`level-sync`), sem coluna nova ou migração. Automaticamente, 30 minutos entre consultas bem-sucedidas; falhas aguardam cinco minutos. Atualização manual ignora esses intervalos, mas respeita um minuto entre tentativas.
- Uma reserva curta impede consultas simultâneas entre abas/processos. Reservas interrompidas podem ser retomadas após um minuto. A conexão com o banco é liberada antes de consultar a fonte (timeout de seis segundos).
- Resposta atrasada não sobrescreve nome ou level editados durante a consulta. Level menor é válido após mortes. Equipamentos são preservados; incompatibilidades continuam visíveis no seletor de equipamentos.
- Somente o dono pode solicitar uma atualização. Perfis comunitários mostram o level salvo; visitar outro personagem não dispara uma consulta nem permite alterá-lo. Falhas retornam mensagem resumida sem dados de conta da fonte.
- Consulta e última confirmação não significam atualização em tempo real no jogo: o site/API pode fornecer dados em cache. O botão não contorna o cache da TibiaData.

Testes usam respostas sintéticas; a revisão visual usa banco descartável e não consulta personagens reais.
