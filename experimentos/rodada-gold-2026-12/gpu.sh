#!/bin/sh
# Uma amostra por segundo: instante, potência (W), memória (MiB), uso (%), temperatura (°C)
while :; do
  echo "$(date +%s.%N | cut -c1-14),$(nvidia-smi --query-gpu=power.draw,memory.used,utilization.gpu,temperature.gpu --format=csv,noheader,nounits | tr -d ' ')"
  sleep 1
done
