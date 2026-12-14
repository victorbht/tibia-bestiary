# Drops de bosses e classificação de raridade

A API pública usada anteriormente informa `rarity=null` em muitos drops. Nesses casos, filtros baseados apenas nesse campo ocultavam itens importantes, apesar de os nomes estarem presentes. Não se deve interpretar uma classificação ausente como ausência de itens raros.

## Referência publicada

`backend/app/data/boss_loot_references.json` reúne fatos de loot de 311 páginas da TibiaWiki BR, das quais 301 têm itens explícitos. Foi preparada a partir dos 316 bosses do catálogo. Cada registro conserva nome, URL da página, revisão, data de consulta e campos de origem. Cinco páginas indisponíveis e dez registros sem itens explícitos continuam usando a API anterior. Não há consulta à wiki durante a abertura de um boss com referência publicada.

O preparador lê `lootcomum`, `lootincomum`, `lootsemiraro`, `lootraro` e `lootmuitoraro`. Em listas gerais ou de invasões, aceita apenas classificações explícitas junto ao link do item, como `(raro)`, `(muito raro)` e `(sempre)`. Quantidades não viram probabilidades. Links de categorias, comentários e notas externas à seção de loot não geram drops. Templates que não puderem ser interpretados ficam sinalizados para revisão.

A fonte de cada lista fica visível no rodapé e na identificação dos raros. Somente `rare` e `very rare` recebem destaque de raro. Semirraro e sempre mantêm sua classificação original, mesmo quando o equipamento é valioso ou o boss é raro. Tags de imbuement/Delivery Task continuam separadas. A lista é uma referência comunitária, não uma garantia de completude ou probabilidade.

Quando a fonte não classifica todos os itens, a interface informa a cobertura incompleta. Se não houver destaques, abre Todos automaticamente, preservando a lista para consulta. Não deduz raridade a partir do preço ou dos itens coletados por jogadores.

## Manutenção

    python3 scripts/build_boss_loot_references.py --cache /caminho/cache-publico

A pasta guarda as respostas públicas para reprodução. Para atualizar a fonte, use uma pasta de cache nova. Revise pendências, campos não interpretados e diferenças antes de publicar o JSON. Somente fatos de drops são versionados; textos completos das páginas ficam no cache local. A data de consulta corresponde ao arquivo de origem, não a uma nova verificação de uma resposta antiga em cache.

## Casos de regressão

Alptramun: Dream Shroud; Arachir the Ancient One: Bloody Edge; Grand Master Oberon: Falcon Plate; Drume: Lion Plate; Timira the Many-Headed: Naga Sword. Testes verificam essas referências sem rede, preservam a distinção entre semirraro/sempre/raro e conferem contagens e fontes da base inteira.
