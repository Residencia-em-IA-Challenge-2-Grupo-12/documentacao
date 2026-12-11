# Rodada de testes contra a gold, dezembro de 2026

Compara LLM único, RAG e multiagente nas mesmas perguntas, por texto e por voz. Método, voz usada e resultados estão em
`docs/pesquisa/rodada-gold.md`.

| Arquivo | Papel |
| :-- | :-- |
| `rodada.py` | fases no processo: `audio`, `checkin`, `guardrails`, `busca`, `geracao`, `juiz` |
| `rodada_http.py` | fases pela API real: `plano`, `plano_corrigido`, `ponta_a_ponta`, `carga` |
| `voz.py` | texto para fala (Piper), ruído rosa e duração |
| `proxy.py`, `gpu.sh` | medem cada chamada de modelo e a GPU |
| `guarda.sh` | pausa a rodada se a GPU ou a CPU esquentam demais |
| `analise.py` | transforma `resultados/*.jsonl` em `resultados/resumo.json` |

## Como rodar

Precisa do repositório da plataforma, do Postgres com a `ouro-teste-v2` em um banco só do teste e do Ollama na porta 11435.

```bash
export PLATAFORMA=/caminho/studybuddy PIPER_PYTHON=/venv/bin/python PIPER_VOZ=/vozes/pt_BR-faber-medium.onnx VOZ_CACHE=/tmp/vozes
source ambiente.sh
python proxy.py resultados/chamadas.jsonl &
sh gpu.sh > resultados/gpu.csv &
./guarda.sh &
cd "$PLATAFORMA/pesquisa"
python "$OLDPWD/rodada.py" audio checkin guardrails busca geracao juiz
python "$OLDPWD/rodada_http.py" plano ponta_a_ponta carga   # com a API em $API
python "$OLDPWD/analise.py" --cobertura
```

`CICLO_MIN` e `DESCANSO_MIN` intercalam trabalho e descanso da GPU. Cada fase retoma de onde parou.
