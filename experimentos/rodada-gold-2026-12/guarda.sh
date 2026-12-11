#!/bin/bash
# Guarda térmica: com 3 leituras seguidas (15 s) da GPU acima de 87 °C ou da CPU acima de 100 °C, congela a rodada
# (SIGSTOP) até a GPU voltar a 70 °C, no máximo 5 min, e registra a pausa em resultados/pausas.csv.
SAIDA="$(dirname "$0")/resultados/pausas.csv"
n=0
while pgrep -f "[r]odada(_http)?.py" >/dev/null; do
  g=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader); c=$(sensors 2>/dev/null | sed -n 's/^Package id 0: *+\([0-9]*\).*/\1/p')
  if [ "$g" -gt 87 ] || [ "${c:-0}" -gt 100 ]; then n=$((n+1)); else n=0; fi
  if [ $n -ge 3 ]; then
    i=$(date +%s); pkill -STOP -f "[r]odada(_http)?.py"
    for k in $(seq 60); do sleep 5; [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader)" -le 70 ] && break; done
    pkill -CONT -f "[r]odada(_http)?.py"; echo "$i,$(date +%s),gpu=$g,cpu=$c" >> "$SAIDA"; n=0
  fi
  sleep 5
done
