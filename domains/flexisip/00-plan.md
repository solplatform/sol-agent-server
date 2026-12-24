# Flex
0. Диагностика (выполнить перед установкой)
   - `cat /etc/os-release | head -5`
   - `which apt dnf yum zypper 2>/dev/null | head -1`
   - `test -w /etc/apt/keyrings && echo writable || echo NOT_WRITABLE`
   - `ls -la /etc/apt/sources.list.d/docker* 2>/dev/null || echo no docker repo`
   - `curl -fsSL -o /dev/null -w "%{http_code}" https://download.docker.com/linux/debian/gpg; echo`
1. Docker|`command -v docker`
1.1 Go|`go version`
2. DB|`sudo mysql -Nse 'SELECT 1 FROM accounts' xmobile_sip`
3. Redis|`redis-cli ping&&redis-cli info persistence|grep -q aof_enabled:1`
4. Flex|`sudo docker top xmobile-flexisip`
5. TURN|`pgrep turnserver&&sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf`
6. Adm|`curl -skf https://<admin-host>:8092/health`
7. Push|`test -s /dev/shm/firebase-service-account.json`
8. Net|`sudo ufw status|grep -qw active&&getent hosts <domain>`
9. Chat|`ss -tln|grep -q 6064&&curl -s -d '' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep 401`
