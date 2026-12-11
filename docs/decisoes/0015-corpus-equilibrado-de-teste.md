# ADR-0015: Corpus de teste fixo e equilibrado, com 20 artigos por tema

- **Status:** Proposta
- **Origem:** estudo `pesquisa/experimentos/corpus/` do repositório da plataforma; [ADR-0011](0011-medalhao-no-databricks.md)

## Contexto

A camada ouro cresce todo dia e pode reprocessar um artigo já publicado. Se cada avaliação usa a ouro do momento, a diferença entre duas medições pode vir da base, e não do modelo ou do prompt que está sendo testado. Além disso, a ouro é desigual: 385 dos 665 artigos da v2 (58%) são de sono, e pausas e planejamento têm 20 cada. Faltava decidir **quantos** artigos entram no teste, **quais** e em que proporção.

## Estudo 1: tamanho da base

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

## Estudo 2: artigos por tema

Com a mesma medição, cada tema foi limitado a um máximo de artigos. Os 52 artigos marcados entram sempre; os demais são sorteados com semente fixa, sem olhar as notas. Entre parênteses, a faixa de 90% em 300 sorteios:

| Máximo por tema | Artigos | Peso do maior tema | Tema certo no top-5 | Artigo marcado no top-5 | Separação (AUC) |
| --: | --: | --: | --: | --: | --: |
| 15 | 120 | 12% | 96,4% (95,2 a 98,8) | 94,2% (92,3 a 94,2) | 0,964 (0,951 a 0,968) |
| **20** | **160** | **12%** | **97,6% (96,4 a 100)** | **94,2% (92,3 a 94,2)** | **0,969 (0,949 a 0,969)** |
| 30 | 217 | 14% | 97,6% (96,4 a 100) | 90,4% (90,4 a 94,2) | 0,966 (0,948 a 0,970) |
| 40 | 250 | 16% | 98,8% (96,4 a 98,8) | 88,5% (88,5 a 94,2) | 0,949 (0,946 a 0,970) |
| 60 | 292 | 21% | 97,6% (96,4 a 98,8) | 84,6% (84,6 a 90,4) | 0,951 (0,944 a 0,969) |
| 100 | 372 | 27% | 95,2% (95,2 a 97,6) | 84,6% (80,8 a 86,5) | 0,945 (0,943 a 0,965) |
| sem limite | 665 | 58% | 94,0% | 78,8% | 0,944 |

1. **O excesso de um tema atrapalha a busca dos outros.** Sem limite, o acerto por tema é 3,6 pontos menor do que com 20 por tema.
2. **De 20 a 60 por tema, o acerto por tema é praticamente o mesmo.** A diferença está na dificuldade: com mais artigos, achar o artigo exato fica mais difícil.
3. **20 é o maior equilíbrio exato possível hoje**, porque pausas e planejamento só têm 20 artigos na ouro v2.

## Decisão

- O corpus padrão é o `ouro-teste-v2`: 160 artigos, 20 de cada um dos 8 temas, com 6.391 trechos da ouro v2 de 10/12/2026.
- O tau é 0,9641, calibrado nele com as 42 perguntas do portão de publicação.
- A lista, com o hash do texto de cada artigo, fica em `pesquisa/metricas/dataset/corpus/`. O avaliador para se o banco tiver artigo a mais, a menos, com texto diferente ou outro tau.
- O crescimento da ouro não muda o corpus. Mudar a cota cria um corpus com outro nome, e as configurações comparadas são medidas de novo nele.
- A cota deve ser revista quando o menor tema passar de 20 artigos na ouro. O comando aceita um máximo geral e cotas próprias por tema.
- O corpus vale para comparar modelos, prompts e agentes. A aplicação e o portão de publicação continuam usando a ouro completa.

O equilíbrio foi escolhido para que cada tema pese o mesmo no teste, e não porque a nota é maior. As notas absolutas deste corpus são **otimistas** em relação à ouro completa; o que ele compara com justiça são configurações entre si.

## Alternativas Consideradas

- **Usar sempre a ouro completa:** medições de datas diferentes deixam de ser comparáveis, e o custo cresce com a base.
- **Fixar só a quantidade e sortear os artigos:** a variação entre sorteios passa da tolerância do portão (estudo 1, item 2).
- **Os 665 artigos, sem equilibrar (`ouro-teste-v1`):** é o teste mais difícil e o mais parecido com a ouro atual, mas 58% dele é sono. Fica guardado para medir o desempenho na proporção real.
- **40 por tema (250 artigos):** teste mais difícil, com acerto por tema equivalente, mas com temas de 20 a 40 artigos. É a candidata natural quando a ouro crescer.

## Consequências

- Duas avaliações com o corpus padrão diferem pelo que foi testado, e não pela base.
- As notas **não preveem o desempenho com a ouro completa nem com 100 mil artigos**: o acerto do artigo marcado cai de 94,2% no corpus para 78,8% com 665, e ainda estava caindo. Antes de publicar uma mudança, ela também deve ser medida na ouro completa.
- Dos 160 artigos, 52 são a origem de perguntas do gabarito. Essa proporção alta também facilita o teste.
- A faixa dos sorteios encolhe em parte porque bases próximas de 665 repetem quase todos os artigos. Por isso o item 2 do estudo 1 usa metades sem repetição.
- As 52 perguntas marcadas foram escritas a partir de trechos destes artigos e ainda não foram revisadas por outra pessoa, o que favorece a busca.
- Diferenças pequenas entre modelos, de poucos pontos, não são conclusivas com 110 perguntas. Aumentar e revisar o gabarito vale mais que aumentar o corpus.
- A cópia dos trechos (33 MB; 118 MB a dos 665) não vai para o Git. Ela precisa ser guardada em local do grupo; sem ela, o corpus só é refeito se a ouro ainda tiver os mesmos textos.

## Como reproduzir

A partir de `pesquisa/`, com a cópia do corpus em `dados/corpus/` e o Ollama com `bge-m3`:

```bash
PYTHONPATH=../api:..:. python -m experimentos.corpus.tamanho                         # estudo 1 (semente 42)
PYTHONPATH=../api:..:. python -m experimentos.corpus.cotas                           # estudo 2
PYTHONPATH=../api:. python -m metricas.gold.corpus equilibrar --origem ouro-teste-v1 --nome NOVO --por-tema 20 --tau 0.9641
DATABASE_URL=... PYTHONPATH=../api:. python -m metricas.gold.corpus montar           # carrega em um banco *_teste
DATABASE_URL=... PYTHONPATH=../api:. python -m metricas.gold.corpus conferir         # confirma que é o padrão
```
