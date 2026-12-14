# Шаг 5: Coturn

Установка и настройка STUN/TURN сервера для WebRTC.

## Установка

```bash
sudo apt install -y coturn
```

## Конфигурация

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

## Запуск

```bash
sudo systemctl enable --now coturn
```

## Проверка

```bash
ss -ulnp | grep 3478
# в каталоге домена: turn_enabled=true
```

## checkCommand (installer)

```bash
systemctl is-active coturn
```

Exit code 0 — Coturn активен, шаг можно пропустить.
