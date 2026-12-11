# ADR-0015: Corpus padrão de teste com 665 artigos fixos

- **Status:** Proposta
- **Origem:** estudo `pesquisa/experimentos/corpus/` do repositório da plataforma; [ADR-0011](0011-medalhao-no-databricks.md)

## Contexto

A camada ouro cresce todo dia e pode reprocessar um artigo já publicado. Se cada avaliação usa a ouro do momento, a diferença entre duas medições pode vir da base, e não do modelo ou do prompt que está sendo testado. Faltava decidir **quantos** artigos entram no teste e **quais**.

## Estudo

A partir dos 665 artigos da ouro v2 (22.600 trechos, vetores `bge-m3`), foram sorteadas 300 bases de cada tamanho. Cada uma recebeu as 110 perguntas do gabarito (84 em escopo e 26 fora), com a mesma distância da API e busca exata, sem LLM. Nas 42 perguntas do portão de publicação, o estudo repetiu os valores oficiais: 87,5% de acerto por tema, AUC 0,8625, recusa sem erro 0,6 e tau 0,933.

Média de cada tamanho e, entre parênteses, a faixa em que caíram 90% dos sorteios:

| Artigos | Tema certo no top-5 | Separação (AUC) | Recusa sem erro | Tau |
| --: | --: | --: | --: | --: |
| 50 | 73,2% (57,1 a 85,7) | 0,920 (0,885 a 0,950) | 49,6% (7,7 a 73,1) | 1,078 (0,960 a 1,217) |
| 100 | 83,5% (72,6 a 91,7) | 0,923 (0,893 a 0,950) | 62,1% (15,2 a 76,9) | 1,011 (0,940 a 1,178) |
| 200 | 88,9% (83,3 a 94,0) | 0,928 (0,909 a 0,948) | 70,3% (53,8 a 76,9) | 0,959 (0,933 a 1,028) |
| 300 | 91,7% (86,9 a 95,3) | 0,931 (0,918 a 0,946) | 72,1% (65,4 a 73,1) | 0,944 (0,933 a 0,963) |
| 400 | 92,9% (89,3 a 96,4) | 0,935 (0,925 a 0,945) | 72,8% (69,2 a 73,1) | 0,938 (0,933 a 0,947) |
| 500 | 93,6% (90,5 a 96,4) | 0,938 (0,931 a 0,946) | 72,9% (69,2 a 73,1) | 0,936 (0,933 a 0,944) |
| 600 | 93,8% (91,7 a 95,2) | 0,942 (0,937 a 0,945) | 73,0% (73,1 a 73,1) | 0,934 (0,933 a 0,937) |
| **665** | **94,0%** | **0,944** | **73,1%** | **0,933** |

Para 52 perguntas, o artigo de origem está marcado. Mantendo esses artigos na base e aumentando o resto, achar o artigo exato fica mais difícil:

| Artigos | Artigo marcado no top-5 | MRR |
| --: | --: | --: |
| 100 | 92,9% | 0,839 |
| 200 | 90,0% | 0,784 |
| 300 | 87,3% | 0,747 |
| 400 | 84,2% | 0,713 |
| 500 | 81,6% | 0,688 |
| **665** | **78,8%** | **0,654** |

O que os números mostram:

1. **O acerto por tema se estabiliza.** De 50 para 300 artigos ele sobe 18,5 pontos; de 500 para 665, só 0,4.
2. **Fixar a quantidade não basta.** Duas bases de 332 artigos, sem nenhum em comum, diferem em média 3,7 pontos no acerto por tema, e 5% dos pares diferem 8,3 ou mais. O portão de publicação reprova uma queda acima de 5 pontos: trocar os artigos já pode reprovar uma versão.
3. **Base pequena deixa o teste fácil.** Com 100 artigos, a busca parece 14 pontos melhor em achar o artigo certo do que com 665.
4. **As perguntas limitam mais que os artigos.** Com os 665 fixos, reamostrar as perguntas faz o acerto por tema variar de 89,3% a 97,6%, uma faixa de 8,3 pontos.

## Decisão

- O corpus padrão é o `ouro-teste-v1`: os 665 artigos e 22.600 trechos da ouro v2 em 10/12/2026, com tau 0,933.
- A lista, com o hash do texto de cada artigo, fica em `pesquisa/metricas/dataset/corpus_ouro.json`.
- O avaliador para se o banco tiver artigo a mais, a menos, com texto diferente ou outro tau.
- O crescimento da ouro não muda o corpus. Um corpus novo recebe outro nome, e as configurações comparadas são medidas de novo nele.
- O corpus vale para comparar modelos, prompts e agentes. A aplicação e o portão de publicação continuam usando a ouro completa.

A escolha de 665 se apoia em três pontos: está no trecho estável da curva, é o teste mais difícil que a ouro permitia na data e contém os 52 artigos marcados. **O estudo não mostra que 665 seja um número ótimo.** Com 500, o acerto por tema seria quase o mesmo, mas o teste seria mais fácil e a economia, pequena: o corpus inteiro ocupa 336 MB no Postgres e é montado em 49 segundos.

## Alternativas Consideradas

- **Usar sempre a ouro completa:** medições de datas diferentes deixam de ser comparáveis, e o custo cresce com a base.
- **Fixar só a quantidade e sortear os artigos:** a variação entre sorteios passa da tolerância do portão (item 2).
- **300 artigos:** já perto da estabilidade, mas com variação maior entre bases e teste mais fácil.
- **160 artigos, 20 por tema:** teve notas **melhores** que os 665 (tema certo 97,0%, AUC 0,962). Não foi escolhida porque não representa a ouro real, em que sono tem 385 dos 665 artigos, e deixa o teste mais fácil. O resultado indica que equilibrar os temas pode ajudar mais a busca do que acrescentar artigos de sono.

## Consequências

- Duas avaliações com o corpus padrão diferem pelo que foi testado, e não pela base.
- As notas **não preveem o desempenho com 100 mil artigos**: o acerto do artigo marcado ainda caía em 665. Antes de crescer muito, é preciso repetir o estudo com a base maior.
- A faixa dos sorteios encolhe em parte porque bases próximas de 665 repetem quase todos os artigos. Por isso o item 2 usa metades sem repetição.
- As 52 perguntas marcadas foram escritas a partir de trechos destes artigos e ainda não foram revisadas por outra pessoa, o que favorece a busca.
- Diferenças pequenas entre modelos, de poucos pontos, não são conclusivas com 110 perguntas. Aumentar e revisar o gabarito vale mais que aumentar o corpus.
- A cópia dos trechos (118 MB) não vai para o Git. Ela precisa ser guardada em local do grupo; sem ela, o corpus só é refeito se a ouro ainda tiver os mesmos textos.

## Como reproduzir

A partir de `pesquisa/`, com a cópia do corpus em `dados/corpus/` e o Ollama com `bge-m3`:

```bash
PYTHONPATH=../api:..:. python -m experimentos.corpus.tamanho                         # refaz as tabelas (semente 42)
DATABASE_URL=... PYTHONPATH=../api:. python -m metricas.gold.corpus montar           # carrega em um banco *_teste
DATABASE_URL=... PYTHONPATH=../api:. python -m metricas.gold.corpus conferir         # confirma que é o padrão
```
