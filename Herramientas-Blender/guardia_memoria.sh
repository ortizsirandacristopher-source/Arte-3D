#!/bin/bash
# Vigila la memoria mientras corre un render largo: si queda menos de 2 GB libre, lo detiene antes de que se congele el equipo.
# Uso: seguro.sh <log> <comando...>  -> sin suspension + vigilante de memoria (mata el grupo si quedan < 2 GB libres)
LOG=$1; shift
setsid "$@" > "$LOG" 2>&1 &
PID=$!; PG=$(ps -o pgid= $PID | tr -d ' ')
MIN=999999
while kill -0 $PID 2>/dev/null; do
  AV=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); [ $AV -lt $MIN ] && MIN=$AV
  if [ $AV -lt 2048 ]; then echo "VIGILANTE: memoria libre ${AV} MB -> detengo el proceso" >> "$LOG"; kill -TERM -$PG; sleep 3; kill -KILL -$PG 2>/dev/null; fi
  sleep 2
done
wait $PID; RC=$?
echo "FIN rc=$RC memoria_libre_minima=${MIN}MB" >> "$LOG"
