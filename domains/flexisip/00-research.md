# Flexisip — исследование среды (до установки)

Read-only аудит:
1. ОС: `cat /etc/os-release; uname -a`
2. Ресурсы: `free -m; df -h; nproc`
3. Права: `whoami; id; sudo -n true && echo sudo_nopasswd=yes`
4. Порты: `ss -tlnp` (5060, 5061, 8092, 6065, 3306, 6379)
5. Компоненты: `command -v docker nginx redis-cli mysql flexisip turnserver`
6. Docker: `docker ps -a`; конфиги: `/etc/flexisip`, `/etc/nginx`, `/etc/redis`
7. checkCommand: `00-plan.md`.

Ищем конфликты: занятые порты, чужой xmobile-flexisip, старые БД.
Отчёт: установлено / отсутствует / проверить нельзя.