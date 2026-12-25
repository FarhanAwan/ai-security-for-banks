#!/usr/bin/env bash
# A small PostgreSQL server only for this lesson. It listens on a file (a socket), not on the network. Run as root in BankLab:
#   bash postgres.sh doors                        try every door
#   bash postgres.sh doors weak/postgres-off.sql  the same with one weakness
#   bash postgres.sh doors pin.sql --own-login    each bank has a login of its own
#   bash postgres.sh sql                          look around yourself with psql (leave with \q)
# The server is made new each time and stopped at the end.
set -euo pipefail
cd "$(dirname "$0")"
DATA=/root/pg-lesson21 RUN=/run/pg-lesson21 BIN=/usr/lib/postgresql/16/bin

if [ "${INSIDE:-}" != yes ]; then
  exec 9>/root/bank.lock; flock -w 240 9 || { echo "another lab is running"; exit 1; }     # one lab at a time
  INSIDE=yes unshare --mount bash "$0" "$@" 9>&- ; exit                                     # a private view of the disk, see below
fi

# PostgreSQL refuses to run as root, and its own user may not enter /root. So we show it only this one folder, under /run.
mkdir -p "$DATA" "$RUN/data"
[ ! -e "$DATA/PG_VERSION" ] || find "$DATA" -mindepth 1 -delete
chown postgres "$DATA" "$RUN"; chmod 700 "$DATA" "$RUN"
mount --bind "$DATA" "$RUN/data"
as() { runuser -u postgres -- "$@"; }
stop() { as "$BIN/pg_ctl" -D "$RUN/data" -m immediate stop >/dev/null 2>&1 || true; }
trap stop EXIT
cd /
as "$BIN/initdb" -D "$RUN/data" -A trust --no-sync -E UTF8 --locale=C.UTF-8 >/dev/null
as "$BIN/pg_ctl" -D "$RUN/data" -w -l "$RUN/data/log" -o "-c listen_addresses='' -k $RUN -c unix_socket_permissions=0700 -c fsync=off" start >/dev/null
cd - >/dev/null
export PGHOST="$RUN"
createdb -U postgres desk

what="${1:-doors}"; shift || true
case "$what" in
  doors) python3 doors.py postgres "$@" ;;
  sql)   psql -X -q -U postgres -d desk -f postgres.sql; psql -X -U "${1:-ten_desk}" -d desk ;;
  *)     sed -n '2,8p' "$0" ;;
esac
