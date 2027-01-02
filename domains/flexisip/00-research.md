# Flexisip — environment research (pre-installation)

Read-only audit:
1. OS: `cat /etc/os-release; uname -a`
2. Resources: `free -m; df -h; nproc`
3. Privileges: `whoami; id; sudo -n true && echo sudo_nopasswd=yes`
4. Ports: `ss -tlnp` (5060, 5061, 8092, 6065, 3306, 6379)
5. Components: `command -v docker nginx redis-cli mysql flexisip turnserver`
6. Docker: `docker ps -a`; configs: `/etc/flexisip`, `/etc/nginx`, `/etc/redis`
7. checkCommand: `00-plan.md`.

Look for conflicts: occupied ports, foreign xmobile-flexisip, old databases.
Report: installed / not installed / cannot verify.
