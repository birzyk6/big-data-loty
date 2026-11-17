#!/usr/bin/env bash
# Argumenty to zweryfikowane pliki YYYY.csv.bz2. Wynik CSV trafia na stdout.
set -euo pipefail
: "${HADOOP_HOME:?Wskaż katalog Hadoop}"
(( $# > 0 )) || { echo "Podaj pliki roczników CSV.bz2" >&2; exit 2; }
export HADOOP_CONF_DIR="${FLIGHTS_STATE:-$PWD/.state}/hdfs/conf"
HDFS="$HADOOP_HOME/bin/hdfs"
STREAMING=("$HADOOP_HOME"/share/hadoop/tools/lib/hadoop-streaming-*.jar)
RUN="/loty/przebiegi/$(date -u +%Y%m%dT%H%M%S)-$$"
"$HDFS" dfs -mkdir -p /loty/dane
inputs=()
years=" "
for file in "$@"; do
  name=$(basename "$file" .bz2)
  [[ "$name" =~ ^[0-9]{4}\.csv$ && -s "$file" && "$years" != *" $name "* ]] || { echo "Nieprawidłowy lub powtórzony rocznik: $file" >&2; exit 1; }
  years+="$name "
  # Suma w nazwie chroni przed pomieszaniem różnych wersji rocznika.
  digest=$(shasum -a 256 "$file" | cut -d' ' -f1)
  dest="/loty/dane/${digest}-$name"
  if ! "$HDFS" dfs -test -e "$dest"; then
    staging="${dest}.tmp-$$"
    bzip2 -dc "$file" | "$HDFS" dfs -put - "$staging"
    "$HDFS" dfs -mv "$staging" "$dest"
  fi
  inputs+=(-input "$dest")
done
"$HADOOP_HOME/bin/hadoop" jar "${STREAMING[0]}" \
  -D mapreduce.job.reduces=1 \
  -files "$PWD/mapper.py,$PWD/reducer.py" \
  "${inputs[@]}" -output "$RUN" -mapper "python3 mapper.py" -reducer "python3 reducer.py" >&2
echo 'rok,miesiac,zaplanowane,odwolane,przekierowane,przyloty_z_pomiarem,brak_pomiaru,spoznione_15_min,srednie_opoznienie_min,spoznione_proc,odwolane_proc'
"$HDFS" dfs -cat "$RUN/part-*" | cut -f1
