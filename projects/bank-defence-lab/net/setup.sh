#!/usr/bin/env bash
# Prepares the Linux "BankLab" for the course. Run once, as root, from Windows:
#   wsl -d BankLab -u root -- bash "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net/setup.sh"
# It only installs packages from Ubuntu's own servers. It can be run again.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "== settings of this Linux"
cat > /etc/wsl.conf <<'CONF'
[boot]
systemd=true
[user]
default=root
[automount]
enabled=true
CONF
touch /etc/cloud/cloud-init.disabled 2>/dev/null || true
echo "== packages"
apt-get update -qq
echo "wireshark-common wireshark-common/install-setuid boolean false" | debconf-set-selections
apt-get install -y -qq --no-install-recommends \
  iproute2 iputils-ping traceroute tcpdump tshark nmap nftables bridge-utils ethtool curl jq \
  frr dnsmasq bind9-dnsutils openssh-server openssh-client python3 python3-yaml python3-cryptography \
  suricata postgresql postgresql-contrib golang-go git >/dev/null
echo "== nothing starts by itself: each lab starts what it needs"
systemctl disable --now frr dnsmasq ssh ssh.socket suricata postgresql 2>/dev/null || true
echo "== versions"
. /etc/os-release; echo "$PRETTY_NAME, kernel $(uname -r)"
/usr/lib/frr/zebra --version | head -1
nft --version; tshark --version 2>/dev/null | head -1; nmap --version | head -1
suricata -V; psql --version; go version; python3 --version
df -h / | tail -1
