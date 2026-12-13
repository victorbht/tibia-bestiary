# Coleta automática de preços — investigação de 13/12/2026

## Teste real: Tibia Market API

- Documentação pública: https://api.tibiamarket.top/docs
- Contrato consultado: https://api.tibiamarket.top/openapi.json
- Endpoints testados: GET /world_data, GET /item_metadata e GET /market_values.
- IDs verificados no catálogo da fonte: Tibia Coin 22118; Gold Token 22721; Silver Token 22516.
- A API respondeu HTTP 200, mas os três ativos em Yubra retornaram observações de 31/08/2026. O campo last_update de Yubra foi 2026-08-31T17:29:47.661048, sem fuso explícito.
- Entre os 113 mundos retornados no teste, a data mais recente listada foi Monza, em 14/11/2026. Isso não oferece preços atuais em 13/12/2026.
- Confirmação externa do problema de atualização: https://tibiawatch.com/en/game-market informa que a fonte parou de atualizar para mundos com leitura antiga.

## Diagnóstico reproduzível

O módulo backend/app/services/market_source_probe.py e o comando abaixo consultam a fonte sem gravar no banco:

    PYTHONPATH=backend backend/.venv311/bin/python scripts/check_market_source.py --world Yubra

O resultado diferencia indisponibilidade, mundo não retornado, ausência de ofertas, dados antigos, cobertura parcial e cobertura recente dos três ativos. Retorna checked_at separado de observed_at. A data de scan sem fuso da fonte é mantida como texto; o instante das ofertas usa o timestamp Unix UTC fornecido.

Valores -1 são tratados como ausentes. Preços booleanos, datas futuras, ofertas cruzadas e IDs inesperados são rejeitados. O diagnóstico não é agendamento, não opera o cliente do Tibia, não importa cotações e não concede badges. Quatro testes cobrem atualidade, falhas e normalização.

## Outra API documentada: Tibia Global Market

- https://tibiaglobalmarket.com/pt/developers
- https://tibiaglobalmarket.com/developers/docs
- https://tibiaglobalmarket.com/pt/developers/terms

A página de desenvolvedores anuncia acesso por chave e módulos pagos. O módulo Market é anunciado por 1.000 TC por 30 dias para 10 mundos. Essa oferta é de uso próprio; publicação em site, aplicativo ou bot exige negociação do plano Pro. Os exemplos de payload são identificados como fictícios pela própria documentação e não comprovam disponibilidade ou atualidade de um mundo específico.

Não foi adquirida assinatura, criada conta, solicitada chave nem feito contato com terceiros. O projeto mantém a preferência de trabalhar com serviços gratuitos. Esta opção não deve ser habilitada para a comunidade com uma licença pessoal.

## Decisão pendente

Definir a infraestrutura de coleta: somente servidor online (requer outra fonte externa atual e adequada ao uso do tracker) ou disponibilidade de um computador com o cliente do Tibia para estudar coleta própria. Nenhum coletor contínuo foi habilitado e nenhum preço antigo substituiu cotações existentes. A alternativa com cliente precisa de uma definição própria do método, cobertura e ambiente antes de implementação.
