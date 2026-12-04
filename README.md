
# Crônicas do Espaço — Relatório consolidado (Partes 1 e 2)

Sistema de consulta e planejamento de missões com dados reais do Sistema Solar.

- **Estruturas de dados:** Tabela Hash, Trie e Árvore B, as três de implementação própria.
- **Algoritmo guloso (Parte 1):** Opção A — triagem de missões.
- **Funcionalidade adicional (Parte 2):** **Opção C** — roteiro de exploração com múltiplos destinos (caixeiro-viajante), resolvido com Held-Karp.

**Executar:** `pip install -r requirements.txt` e `python main.py`
(opcional: copie `.env.example` para `.env` e coloque o token em `SOLAR_API_KEY`).

**Testes:** `python testes.py` — 55 verificações, agrupadas pelos seis itens exigidos na Seção 8 do enunciado.

## 1. Fonte de dados

- **API:** The Solar System OpenData — https://api.le-systeme-solaire.net
- **Justificativa:** dados reais, JSON, ~550 corpos (planetas, luas, asteroides, cometas) com atributos físicos e orbitais suficientes para busca, filtro e otimização.
- **Endpoint:** `GET /rest/bodies` (cabeçalho `Authorization: Bearer <token>`)
- **Exemplo:** `GET https://api.le-systeme-solaire.net/rest/bodies`
- **Estrutura retornada:** `{"bodies": [ {...}, ... ]}`. Campos usados de cada corpo: `id`, `englishName`, `bodyType`, `isPlanet`, `mass{massValue,massExponent}`, `gravity`, `meanRadius`, `semimajorAxis`, `aroundPlanet{planet}`, `avgTemp`, `moons[]`.
- **Módulo de aquisição (`aquisicao/api_solar.py`):** faz o GET em tempo de execução (Nível 1), grava o JSON localmente e, se a API falhar, usa o `bodies.json` local como contingência. Os dados são mapeados para objetos `CorpoCeleste` e guardados na tabela hash.

## 2. Modelagem

- **`CorpoCeleste`** (`modelos/corpoceleste.py`): id, nome, tipo, eh_planeta, massa (kg), gravidade (m/s²), raio (km), dist_orbital (km), ao_redor_de, temp_media (K), num_luas. `from_api` converte o JSON (ex.: massa = valor × 10^expoente).
- **Chave da hash:** nome em inglês, minúsculo.
- **Operações do menu (`main.py`):**

  1. *Consultar* corpo pelo nome exato (busca na hash, O(1) esperado);
  2. *Pesquisar* por trecho do nome;
  3. *Listar/filtrar* por tipo e gravidade mínima;
  4. *Planejar missão* (guloso);
  5. *Métricas* da hash (colisões, load factor, rehashes).
  6. *Comparar dois corpos* (operação adicional, tópico 6.4): exibe lado a lado
     tipo, massa, gravidade, raio, distância orbital, temperatura e número de luas
     de dois corpos. Justificativa: ao planejar uma missão, é preciso contrastar
     candidatos (ex.: Mars vs. Moon) antes de decidir o destino. Usa duas buscas
     na tabela hash, O(1) esperado cada.
- **Decisão:** pesquisa por trecho e filtros percorrem a hash inteira (`valores()`), O(n). Buscas por prefixo eficientes ficam para a Trie e consultas por faixa (ex.: distância) para a Árvore B, na Parte 2 (interfaces em `estruturas/interfaces.py`).

## 3. Estrutura de dados: Tabela Hash

- **Implementação própria** (`estruturas/tabela_hash.py`): vetor de buckets com listas encadeadas, função hash polinomial (base 31), tamanho inicial 16, dobra de tamanho (*rehash*) quando o fator de carga chega a 0,75. Nenhum `dict` é usado.
- **Justificativa:** o uso principal é localizar um corpo pelo nome, e a hash dá O(1) esperado para isso, sem precisar de ordenação.
- **Operações:** `inserir` (atualiza se a chave existe), `buscar`, `remover`, `_rehash`, `load_factor`, `valores`.
- **Complexidade:** inserir/buscar/remover O(1) esperado e O(n) no pior caso (todas as chaves no mesmo bucket); inserir com rehash O(n) pontual, mas O(1) amortizado (seção 4).
- **Instrumentação (impressa no terminal ao iniciar e na opção 5):** contador de colisões (inserção em bucket já ocupado, inclusive durante rehash), número de rehashes, tamanho e fator de carga atual. Resultado com a base atual: 554 corpos, tamanho 1024, 6 rehashes, 355 colisões, load factor 0,541.
- **Interfaces das demais estruturas:** `TrieInterface` (inserir, buscar, buscar_prefixo, remover, nos_visitados) e `ArvoreBInterface` (inserir, buscar, buscar_faixa, remover, total_splits, altura), em `estruturas/interfaces.py`. O sistema depende só desses contratos.

## 4. Análise amortizada: rehash

**Pior caso:** um único `inserir` que dispara o rehash move todos os ~0,75·T elementos para a nova tabela: O(n). Tratar *toda* inserção como O(n) é muito pessimista.

**Análise agregada.** O rehash ocorre quando n = 0,75·T e o tamanho passa a 2T. Começando em T = 16, os rehashes ocorrem nos tamanhos 16, 32, 64, ..., T_f, movendo 0,75·T elementos cada. O custo total de rehash nas n inserções é:

0,75·(16 + 32 + ... + T_f) < 0,75 · 2·T_f = 1,5·T_f = 2·n_f ≤ 2n,

pois a soma geométrica é menor que 2·T_f e n_f = 0,75·T_f é o número de elementos no último rehash. Somando as n inserções simples (custo O(1) esperado cada), o custo total é ≤ n + 2n = 3n, ou seja, **O(1) amortizado por inserção**.

**Método contábil.** Cobrar 3 moedas por inserção: 1 paga a própria inserção e 2 ficam guardadas. Após um rehash para tamanho T a carga é 0,375, então ocorrem 0,375·T inserções até o próximo rehash, acumulando 2 · 0,375·T = 0,75·T moedas, exatamente o custo de mover os 0,75·T elementos no próximo rehash. O saldo nunca fica negativo, logo o custo amortizado é 3 = O(1).

**Conferência experimental:** nas 554 inserções houve 6 rehashes, movendo 12+24+48+96+192+384 = 756 elementos, que é ≤ 2·554 = 1108, como previsto.

## 5. Algoritmo guloso: Opção A (triagem de missões)

- **Problema:** escolher destinos para visitar com um **orçamento limitado de distância total** (km), maximizando o potencial científico somado.
- **Candidato:** corpo com `dist_orbital` (custo) e `potencial = num_luas + 1 (se planeta anão) + 0,1·gravidade` (benefício).
- **Estratégia:** ordenar por razão benefício/custo (potencial ÷ distância) decrescente e escolher cada candidato enquanto couber no orçamento restante. Custo O(n log n).
- **Justificativa do critério:** a razão prioriza o que rende mais ciência por km gasto, e é a heurística clássica para a mochila (*knapsack*).
- **Resultado:** a lista de destinos escolhidos, o custo total e a sobra do orçamento são impressos na opção 4.
- **Limitações:** o problema é uma mochila 0/1, e o guloso por razão **não garante o ótimo**. Exemplo: orçamento 10, itens A (custo 6, benefício 7), B (custo 5, benefício 5), C (custo 5, benefício 5): o guloso escolhe A (razão 1,17) e sobram 4, que não cabem em B nem C, total 7; o ótimo é B+C, total 10. Além disso, o potencial é uma métrica simplificada (e a `dist_orbital` de luas é a distância até o planeta, não até a Terra), então os resultados são indicativos.

# Parte 2

Na parte 2 entram a Trie e a Árvore B, também feitas do zero. Os mesmos objetos `CorpoCeleste` são colocados nas três estruturas (hash, trie e árvore B) quando o programa carrega os dados. Cada estrutura guarda só uma referência para o objeto, então nada é copiado.

Opções novas no menu:

  7. *Buscar por prefixo* (trie);
  8. *Buscar por distância* orbital entre um mínimo e um máximo (árvore B);
  9. *Remover corpo* das três estruturas;
 10. *Rotas* — submenu com as cinco funcionalidades de rede (seção 8 deste relatório);
 11. *Otimizar recursos* com programação dinâmica (seção 9);
 12. *Roteiro multi-destino* com Held-Karp (seção 10).

## 6. Trie: busca por prefixo

- **Implementação** (`estruturas/trie.py`): cada nó guarda uma letra (`char`), a lista de filhos, um `fim` que marca se ali termina um nome e o `valor`, que aponta para o `CorpoCeleste` quando `fim` é verdadeiro. A raiz não tem letra.
- **Filhos em lista:** a gente pensou em usar um vetor de 256 posições (uma para cada caractere), mas a maioria dos nós tem só um ou dois filhos, então quase todo o vetor ficaria vazio. Com lista, cada nó guarda só os filhos que existem. Os filhos são inseridos já em ordem alfabética, por isso o `buscar_prefixo` devolve os nomes ordenados sem precisar ordenar depois.
- **Chave:** o nome em minúsculo, igual à hash.
- **Operações:**
  - `inserir`: desce letra por letra, criando os nós que faltam, e marca o fim no último;
  - `buscar`: desce pelo nome e confere se o último nó tem `fim`;
  - `buscar_prefixo`: desce até o fim do prefixo e depois percorre todos os nós abaixo dele, juntando os corpos;
  - `remover`: desmarca o fim e depois volta pelo caminho apagando os nós que ficaram sem filhos e que não são fim de outro nome.
- **Complexidade:** com m = tamanho do nome e σ = número de filhos de um nó, inserir, buscar e remover são O(m·σ), porque em cada letra é preciso procurar o filho na lista. Como σ é pequeno na prática, fica perto de O(m). O `buscar_prefixo` é O(m·σ + k), onde k é o número de nós abaixo do prefixo.
- **Instrumentação:** `nos_visitados` conta os nós percorridos na última operação. Com a base atual a trie tem 2083 nós para 554 nomes. Exemplos: o prefixo "mar" visita 9 nós e acha 2 corpos (Margaret e Mars); o prefixo "s" visita 486 nós e acha 313 corpos (muitas luas pequenas têm nome do tipo "S/2004 ...").

## 7. Árvore B: busca por faixa de distância

- **Implementação** (`estruturas/arvore_b.py`): seguimos o modelo do Cormen, com grau mínimo t = 3. Cada nó tem no máximo 2t-1 = 5 chaves e no mínimo t-1 = 2 (a raiz pode ter menos).
- **Chave:** `dist_orbital` em km. Corpos sem distância não entram na árvore.
- **Valores:** cada chave guarda uma lista de corpos, porque alguns corpos têm exatamente a mesma distância orbital. Se a chave já existe, o corpo só é colocado na lista dela.
- **Por que árvore B aqui:** a hash não serve para perguntas do tipo "quais corpos estão entre 100 e 250 milhões de km", porque ela não guarda nada em ordem. Na árvore B as chaves ficam ordenadas, então dá para achar o começo da faixa e ir pegando as chaves seguintes.
- **Operações:**
  - `inserir`: desce até a folha certa. Antes de descer para um filho cheio, ele é dividido (`dividir`): a chave do meio sobe para o pai e a metade da direita vira um nó novo. Se a raiz estiver cheia, ela é dividida e uma raiz nova é criada em cima, que é o único jeito da árvore crescer;
  - `buscar`: em cada nó procura a posição da chave e, se não estiver ali, desce para o filho daquela posição;
  - `buscar_faixa`: pula as chaves menores que o mínimo e vai descendo só nos filhos que podem ter chaves dentro da faixa;
  - `remover`: segue os casos do livro. Se a chave está numa folha, só tira (caso 1). Se está num nó interno, troca pelo antecessor (2a) ou pelo sucessor (2b), ou junta os dois filhos se os dois estiverem no mínimo (2c). Se a chave está mais embaixo, antes de descer garante que o filho tem pelo menos t chaves, pegando emprestado de um irmão ou juntando com ele (caso 3). Se a raiz fica vazia, o filho dela vira a raiz.
- **Complexidade:** com n chaves, a altura é O(log_t n). Buscar, inserir e remover são O(t · log_t n), e como t é fixo, O(log n). O `buscar_faixa` é O(log n + k), onde k é a quantidade de chaves dentro da faixa.
- **Instrumentação:** `total_splits` e `altura`, impressos ao iniciar e na opção 5. Com a base atual: 548 distâncias diferentes, altura 5 e 167 splits. A faixa de 100 a 250 milhões de km devolve 14 corpos (de Venus até Didymos).

## 8. Rede de exploração e planejamento de operações

Tudo em `grafos/rede.py`, acessível pelo submenu da opção 10. A representação usa a biblioteca `networkx` para os algoritmos de grafo. O enunciado da Parte 2 restringe o uso de bibliotecas apenas às três estruturas avançadas (Seção 3) e declara, na Seção 5, que não determina o algoritmo a ser empregado em cada funcionalidade.

### 8.1. Modelagem

São **três grafos distintos**, porque as três relações têm naturezas diferentes:

| Grafo | Tipo | Peso | O que representa |
| --- | --- | --- | --- |
| Rotas | Não dirigido | Distância em km | Deslocamento entre corpos. Ir e voltar custa o mesmo |
| Dependências | Dirigido, sem peso | — | Qual missão precisa estar pronta antes de qual |
| Transporte | Dirigido | Capacidade em toneladas por janela | Quanta carga cabe em cada trecho |

- **Nós do grafo de rotas:** 20 corpos escolhidos à mão na lista `NOMES` (Sol, os oito planetas, a Lua, as quatro luas galileanas, Titã, Ceres e os quatro planetas anões), em ordem de distância do Sol. Usar os 554 corpos da API deixaria qualquer saída ilegível e inviabilizaria o Held-Karp.
- **Arestas:** 22 no total. Cada corpo que orbita o Sol liga ao seguinte na ordem; cada lua liga ao seu planeta e à lua irmã do mesmo planeta.
- **Peso das rotas:** aproximação em linha reta. Entre dois corpos de mesmo centro, a diferença das distâncias orbitais; entre uma lua e seu planeta, a distância orbital da lua. Mecânica orbital real está fora do escopo da disciplina.
- **Dependências:** 9 pares definidos pelo grupo em `DEPENDENCIAS`, descrevendo uma campanha que vai da base lunar até o pouso em Titã.
- **Capacidades:** 11 trechos definidos pelo grupo em `TRANSPORTE`, em toneladas por janela de lançamento.

### 8.2. Funcionalidades (subitens 5.1 a 5.5 do enunciado)

| Subitem | Funcionalidade | Algoritmo | Complexidade |
| --- | --- | --- | --- |
| 5.1 | Planejamento de deslocamentos | Dijkstra | O((V+E) log V) |
| 5.2 | Organização de atividades | Ordenação topológica com detecção de ciclo | O(V+E) |
| 5.3 | Planejamento de conexões | Kruskal (árvore geradora mínima) | O(E log E) |
| 5.4 | Transferência de recursos | Edmonds-Karp e corte mínimo | O(V·E²) |
| 5.5 | Análise das relações | Base de ciclos, componentes conexas, graus e pontos de articulação | O(V+E) |

**5.1 — Deslocamentos.** `menor_caminho` devolve o percurso e o custo acumulado, ou `None` quando um dos corpos não está na rede ou não existe caminho. Exemplo real:

```
earth -> mars -> 1 ceres -> jupiter -> saturn -> titan
Distância total: 1.278.290.264 km
```

**5.2 — Atividades.** `ordem_missoes` devolve `(sequência, None)` quando o grafo de dependências é acíclico e `(None, ciclo)` quando não é, listando as arestas que fecham o ciclo. Com as dependências atuais a sequência obtida é: base na lua, base em marte, estação em ceres, sonda em jupiter, pouso em europa, pouso em ganymede, sonda em saturno, pouso em titan. O caminho do ciclo é exercitado no arquivo de testes, acrescentando a aresta `("pouso em titan", "base na lua")`.

**5.3 — Conexões.** `arvore_minima` devolve as ligações escolhidas e o custo total. Resultado atual: **19 arestas e 10.183.611.817 km**. Como a rede tem 20 nós e é conexa, uma árvore geradora tem necessariamente n-1 = 19 arestas, o que serve de verificação.

**5.4 — Transferência.** `fluxo_maximo` devolve o valor e as conexões que limitam o resultado (o corte mínimo). Pelo teorema do fluxo máximo e corte mínimo, a soma das capacidades do corte é igual ao fluxo, e isso é verificado nos testes. Exemplos:

| Origem e destino | Fluxo máximo | Conexões que limitam |
| --- | --- | --- |
| earth → titan | 12 t | saturn → titan (12) |
| earth → ganymede | 33 t | jupiter → ganymede (25) e europa → ganymede (8) |

**5.5 — Análise.** `analisar_rede` devolve a base de ciclos, se a rede é conexa, o número de componentes, o grau de cada corpo e os **corpos críticos** (pontos de articulação, cuja remoção parte a rede). Resultado atual: rede conexa, 1 componente, 3 ciclos independentes e 12 corpos críticos. Os 3 ciclos conferem com o número ciclomático E - V + 1 = 22 - 20 + 1 = 3. Júpiter é o corpo de maior grau (6), por concentrar as quatro luas galileanas.

**Contribuição para o planejamento:** os corpos críticos indicam onde uma rota alternativa valeria mais; os ciclos indicam os únicos trechos com redundância; o grau indica os entroncamentos naturais para uma base de reabastecimento.

### 8.3. Limitações

- A distância em linha reta ignora posição orbital no tempo: na prática a distância entre dois planetas varia conforme a época do lançamento.
- As dependências e as capacidades foram definidas pelo grupo, não vêm da API, porque a API não fornece dados logísticos.
- A rede é quase um caminho, com poucos ciclos; redes mais densas exercitariam melhor a análise de conectividade.

## 9. Otimização de recursos com programação dinâmica

Em `otimizacao/mochila_dp.py`, menu opção 11.

### 9.1. Formulação

**Problema.** A agência tem uma janela de lançamento com dois recursos limitados e precisa escolher o conjunto de destinos que maximiza o retorno científico sem estourar nenhum deles.

É uma **mochila 0/1 com duas restrições**: ou o destino entra inteiro na missão ou não entra. O enunciado exige decisões combinatórias, não apenas ordenação ou seleção direta dos elementos de maior valor — é exatamente o caso aqui, e é o que separa esta solução do guloso da Parte 1.

| Elemento | Definição | Justificativa |
| --- | --- | --- |
| Objetivo | Maximizar o potencial científico somado | Mesma métrica de benefício da Parte 1, para que as duas soluções sejam comparáveis |
| Restrição 1 | Combustível, em unidades de 100 milhões de km | Obtido pelo **Dijkstra** da seção 8, partindo da Terra |
| Restrição 2 | Orçamento, em milhões de créditos | `5 + round(gravidade × 1.5)`: módulo de pouso dimensionado pela gravidade, mais o custo fixo do instrumento |
| Candidatos | Os 19 corpos da rede, exceto a base | Mantém a PD acoplada ao módulo de grafos e a tabela com tamanho tratável |
| Valor | `min(luas, 10) + 1 se anão + 0.1 × gravidade` | O número de luas satura em 10 porque uma janela de missão não consegue estudar mais que isso |

Duas decisões merecem destaque. Primeira: o custo de combustível vem do **menor caminho na rede**, não da distância orbital crua — isso corrige um defeito reconhecido na Parte 1, em que a `dist_orbital` de uma lua é a distância até o planeta dela, não até a Terra. Segunda: as duas restrições são **independentes entre si**. Vênus é perto e caro (gravidade alta), Plutão é longe e barato. Se as duas crescessem juntas, o problema seria uma mochila de uma dimensão disfarçada.

### 9.2. Solução implementada

`dp[i][f][o]` = melhor potencial usando apenas os `i` primeiros destinos, gastando no máximo `f` de combustível e `o` de orçamento.

```
dp[i][f][o] = max( dp[i-1][f][o],                            (não leva o destino i)
                   dp[i-1][f - c_i][o - b_i] + v_i )         (leva o destino i)
```

Caso base `dp[0][f][o] = 0`. A resposta é `dp[n][limite_comb][limite_orc]`.

A **reconstrução** percorre a tabela de trás para frente: se `dp[i][f][o]` difere de `dp[i-1][f][o]`, o destino `i` foi levado — registra-se o destino e descontam-se os dois custos. A comparação de ponto flutuante é exata aqui porque, quando o destino não é levado, o valor é copiado da linha anterior, não recalculado.

### 9.3. Complexidade

Tempo e memória **O(n × F × O)**, com n destinos e F, O os limites informados. Com n = 19, F = 60 e O = 100 são cerca de 115 mil células e a execução leva 0,01 s. Os limites são travados em 200 cada porque a tabela cresce com o **produto** dos dois.

A memória pode cair para O(F × O) guardando apenas a camada `i-1` e iterando `f` e `o` de trás para frente. A tabela tridimensional foi mantida porque torna a reconstrução direta; a versão econômica exigiria uma tabela de escolhas à parte de qualquer maneira.

### 9.4. Resultados

Com combustível 60 e orçamento 100: Mars, Jupiter, Io, Saturn e Uranus — 56 de 60 de combustível, 100 de 100 de orçamento, potencial 36,96.

**Comparação com o guloso da Parte 1.** Nos mesmos limites de combustível 30 e orçamento 60:

| Estratégia | Destinos escolhidos | Potencial |
| --- | --- | --- |
| Guloso (Parte 1) | Saturn, Mars, Venus, Moon | 14,46 |
| Programação dinâmica | Moon, Mars, Jupiter | **15,01** |

O guloso escolhe Saturno primeiro por ter a melhor razão benefício/custo e depois não sobra orçamento para Júpiter, que vale mais. A PD avalia a combinação inteira. Esse é exatamente o cenário de falha que a Parte 1 já documentava na seção 5 e que a Parte 2 resolve.

### 9.5. Limitações

- Cada destino é tratado como um lançamento **independente** partindo da Terra; os custos somam sem considerar que uma mesma sonda poderia encadear destinos. Esse encadeamento é justamente o problema da seção 10.
- O potencial científico é uma métrica definida pelo grupo, não um dado da API.
- Os custos precisam ser inteiros porque indexam a tabela, o que introduz um arredondamento de até uma unidade por destino.

## 10. Funcionalidade adicional: Opção C — roteiro com múltiplos destinos

**Opção escolhida: C** (caixeiro-viajante simplificado). Em `otimizacao/roteiro_held_karp.py`, menu opção 12.

### 10.1. Descrição e modelagem

Uma sonda sai da base, precisa visitar um conjunto de destinos em qualquer ordem e retornar à base. Busca-se a ordem de menor distância total.

**Decisão central de modelagem:** a rede de rotas **não é completa** — não existe aresta direta entre Marte e Urano. O custo entre dois destinos é então o **menor caminho entre eles na rede**, calculado com Dijkstra. Com isso o problema passa a ser um caixeiro-viajante sobre um grafo completo, e os custos respeitam a desigualdade triangular: ir direto nunca é pior do que passar por um terceiro ponto.

Destinos repetidos na entrada são deduplicados, porque digitar o mesmo destino duas vezes não altera a resposta correta.

### 10.2. Solução implementada

Held-Karp é programação dinâmica sobre **subconjuntos** de destinos, representados como máscara de bits:

`dp[mascara][j]` = menor custo para sair da base, visitar exatamente os destinos marcados em `mascara` e parar no destino `j`.

1. **Caso base:** `dp[1 << j][j] = matriz[0][j+1]` — sair da base direto para `j`.
2. **Transição:** estando em `j`, tenta ir para cada `k` ainda não visitado, atualizando `dp[mascara | (1<<k)][k]`.
3. **Fechamento:** com a máscara cheia, soma o retorno à base e toma o mínimo.

A reconstrução usa a tabela `pai[mascara][j]` e desfaz a máscara bit a bit com `mascara ^= (1 << j)`.

### 10.3. Complexidade e delimitação das instâncias

**O(2^m · m²)** de tempo e **O(2^m · m)** de memória, com m destinos, contra O(m!) da força bruta. Para 12 destinos são cerca de 590 mil operações, contra 479 milhões de permutações.

O sistema trava em `LIMITE_DESTINOS = 12`. A justificativa é medida na própria rede do trabalho:

| Destinos | Tempo |
| --- | --- |
| 10 | 0,01 s |
| 12 | 0,04 s |
| 14 | 0,15 s |
| 16 | 0,79 s |

Cada destino a mais multiplica o custo por cerca de 4: dobra o número de subconjuntos e aumenta o fator m². O limite de 12 é conservador de propósito — mantém a resposta instantânea na demonstração e deixa o crescimento exponencial evidente.

### 10.4. Exemplo de execução

Entrada: base `earth`, destinos `mars, europa, titan, 1 ceres, uranus`.

```
Ordem de visita: earth -> 1 ceres -> uranus -> titan -> europa -> mars -> earth
Custo total: 5.445.906.256 km
Trajeto real na rede: earth -> mars -> 1 ceres -> jupiter -> saturn -> uranus -> saturn
                      -> titan -> saturn -> jupiter -> europa -> jupiter -> 1 ceres -> mars -> earth
```

O trajeto real passa **duas vezes** por Saturno e Júpiter. Não é defeito: a rede é quase uma linha reta, então para visitar uma lua a sonda precisa entrar e sair pelo planeta. É por isso que a matriz é montada com menor caminho em vez de aresta direta, e por isso o sistema exibe a ordem de visita e o trajeto expandido separadamente.

### 10.5. Limitações

- O limite de 12 destinos é inerente ao algoritmo exato; acima disso seria necessário recorrer a heurísticas, que não garantem o ótimo.
- O custo considera apenas distância percorrida, não tempo de janela nem combustível consumido em manobras.
- A sonda retorna sempre à base de partida; roteiros abertos exigiriam outra formulação.

## 11. Testes

**Executar:** `python testes.py`. Não é necessário instalar nada além do `requirements.txt`.

Os testes carregam os dados pelo mesmo caminho do sistema (`carregar()`), de modo que exercitam de fato as três estruturas, os três grafos e os dois módulos de otimização — e não versões isoladas deles. Estão agrupados exatamente pelos seis itens exigidos na Seção 8 do enunciado.

| Item do enunciado | O que é verificado |
| --- | --- |
| Casos usuais de execução | Busca na hash, prefixo na trie, faixa na árvore B, Dijkstra, ordenação topológica, Kruskal, fluxo máximo, PD e roteiro com 3 destinos |
| Casos-limite | PD com limite zero e sem espaço, roteiro com 1 destino, prefixo e faixa sem resultado, remoção de corpo que divide a distância orbital com outro |
| Situações sem solução viável | Caminho inexistente, ciclo nas dependências, fluxo com origem igual ao destino, destino fora da rede, roteiro sem destinos, roteiro acima do limite |
| Entradas de tamanhos diferentes | Held-Karp de 1 a 10 destinos, PD com 5, 10 e 19 candidatos |
| Consistência dos resultados | PD contra força bruta, Held-Karp contra todas as permutações, soma das arestas de Kruskal, fluxo máximo igual ao corte mínimo, PD nunca abaixo do guloso |
| Resultado determinável previamente | Terra-Marte igual à diferença das distâncias orbitais, Terra-Lua igual à distância orbital da Lua, prefixo "mar" com exatamente Margaret e Mars, simetria da rota |

**Resultado atual: 55 verificações, 0 falhas.** O programa termina com código de saída 1 se qualquer verificação falhar.

As verificações de consistência são as mais fortes porque confrontam cada algoritmo com um resultado calculado de outra forma: a PD é comparada com a enumeração dos 2^n subconjuntos em três instâncias de 14 candidatos, e o Held-Karp é comparado com todas as permutações para 2, 3, 4 e 5 destinos. Em todos os casos os valores coincidem exatamente.

## 12. Integração, alterações desde a Parte 1 e limitações conhecidas

### 12.1. Alterações realizadas desde a Parte 1

| Alteração | Detalhe |
| --- | --- |
| Trie e Árvore B implementadas | Na Parte 1 existiam apenas as interfaces em `estruturas/interfaces.py` |
| Interfaces preservadas | `Trie` e `ArvoreB` herdam das classes abstratas sem nenhuma alteração de assinatura |
| Carga alimenta as três estruturas | `carregar()` insere o mesmo objeto `CorpoCeleste` na hash, na trie e na árvore B |
| Novo módulo `grafos/rede.py` | Os três grafos e as cinco funcionalidades da Seção 5 |
| Novo pacote `otimizacao/` | `mochila_dp.py` (programação dinâmica) e `roteiro_held_karp.py` (Opção C) |
| Menu ampliado | Opções 7 a 12 acrescentadas; opções 1 a 6 da Parte 1 preservadas e operacionais |
| Tratamento de entrada corrigido | `missao()` e `listar()` passaram a validar número antes de converter, em vez de deixar escapar `ValueError` |
| Nova dependência | `networkx`, declarada em `requirements.txt` |
| Novo arquivo de testes | `testes.py`, com 55 verificações |

### 12.2. Como os módulos se integram

A **API** alimenta os objetos `CorpoCeleste`, que entram nas **três estruturas**. A **tabela hash** resolve os nomes que montam o **grafo de rotas**. O **Dijkstra** desse grafo calcula o custo de combustível usado pela **programação dinâmica** e a matriz de custos usada pelo **Held-Karp**. Nenhum módulo foi escrito isolado dos demais, e a opção 9 demonstra a integração no sentido inverso, removendo um corpo das três estruturas de uma só vez.

### 12.3. Limitações conhecidas e possíveis extensões

- A distância entre corpos é uma aproximação em linha reta e não considera a posição orbital no tempo.
- Dependências e capacidades de transporte são definidas pelo grupo, por não existirem na API.
- O potencial científico é uma métrica própria, com saturação arbitrária em 10 luas.
- O Held-Karp é exato mas limitado a 12 destinos; uma extensão natural seria oferecer uma heurística (vizinho mais próximo com melhoria 2-opt) para instâncias maiores, exibindo a diferença em relação ao ótimo quando ambos couberem.
- A rede poderia ganhar rotas alternativas entre planetas, o que tornaria a análise de corpos críticos e de ciclos mais informativa.
