# Шаг 5: Coturn

Installation step 5 of 8 for Flexisip exchange node: Coturn STUN/TURN server. This is step 5 of 8. Installation plan step by step.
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
systemctl is-active --quiet coturn 2>/dev/null || pgrep -x turnserver >/dev/null
```

Exit code 0 — Coturn активен (systemd-сервис или процесс `turnserver`), шаг можно пропустить.

> **Примечание:** Если Coturn уже установлен — не перезаписывайте `turnserver.conf` без бэкапа; проверьте `external-ip` и `listening-port`:
> ```bash
> sudo cp /etc/turnserver.conf /etc/turnserver.conf.bak
> # ... вносите изменения ...
> sudo systemctl restart coturn
> ```
