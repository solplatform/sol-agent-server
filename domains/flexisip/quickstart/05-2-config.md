Шаг 5: Конфигурация

В `/etc/turnserver.conf` (идея):

```text
listening-port=3478
external-ip=<public-ip>
# lab NAT: external-ip=<public-ip>/<private-ip>
min-port=49152
max-port=49252
no-cli
# lab: no-auth; prod — use-auth-secret
```
