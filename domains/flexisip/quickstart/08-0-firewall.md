Шаг 8: Firewall (UFW)

```bash
set -e
command -v ufw >/dev/null || sudo apt-get install -y ufw
SSH_PORT=$(sudo sshd -T 2>/dev/null | awk '/^port /{print $2; exit}'); SSH_PORT=${SSH_PORT:-22}
sudo ufw allow "${SSH_PORT}/tcp"
for p in 80/tcp 443/tcp 5060/tcp 5061/tcp 8092/tcp 3478/udp 49152:49252/udp 10000:20000/udp; do sudo ufw allow $p; done
sudo ufw --force enable
sudo install -d /etc/xmobile
sudo touch /etc/xmobile/.net_configured
```

Откройте те же порты в security group провайдера. 6379 (redis) и 3306 (mysql) наружу не открывать.