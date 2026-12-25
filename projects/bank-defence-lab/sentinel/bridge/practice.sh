#!/usr/bin/env bash
# The approved order meets a real firewall: the router of the practice bank. From Windows:
#   wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/sentinel/bridge/practice.sh" <first 8 letters of the order>
# It opens the bank, knocks on all doors, carries out the order, knocks again, waits until the block ends, and closes the bank.
set -uo pipefail
cd "$(dirname "$0")/../.."
ORDER="sentinel/data/orders/${1:?which order? The first 8 letters}.order"
[ -f "$ORDER" ] || { echo "no such order: $ORDER"; exit 1; }
exec 9>/root/bank.lock; flock -w 240 9 || { echo "another lab is running"; exit 1; }
BANK=net/bank.py; SECONDS_BLOCKED=20
trap 'python3 "$BANK" down 9>&-' EXIT
doors() { python3 "$BANK" test -v | grep -v "ok, closed"; }
python3 "$BANK" up 9>&-
echo; echo "== 1. before"; doors
echo; echo "== 2. the bridge gets the order"
python3 -m sentinel.bridge.bridge run "$ORDER" --real --seconds $SECONDS_BLOCKED; T=$(date +%s)
ip netns exec hq-rtr nft list set inet sentinel blocked 2>/dev/null | grep elements
echo; echo "== 3. now"; doors
echo; echo "== 4. the same order once more"
python3 -m sentinel.bridge.bridge run "$ORDER" --real --seconds $SECONDS_BLOCKED
W=$(( SECONDS_BLOCKED + 1 - $(date +%s) + T )); [ $W -gt 0 ] && sleep $W
echo; echo "== 5. $SECONDS_BLOCKED seconds later"; doors | tail -1
