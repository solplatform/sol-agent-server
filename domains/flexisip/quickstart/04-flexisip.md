# Шаг 4: Flexisip proxy

Installation step 4 of 8 for Flexisip exchange node: Flexisip proxy. This is step 4 of 8. Installation plan step by step.
Запуск Flexisip proxy с конфигурацией SOCI → MySQL, Registrar → Redis, MediaRelay.

## Конфигурация

Создайте `/etc/flexisip/flexisip.conf` (минимум):

```ini
[SOCI]
enabled=true

[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='<flexisip-password>' host=127.0.0.1 port=3306
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
filter=request.method == 'REGISTER'

[module::Registrar]
db-implementation=redis
max-expires=31536000
enable-gruu=true
unique-id-parameters=+sip.instance

[module::Router]
fork-late=true
parent-domain-fallback=false

[module::MediaRelay]
enabled=true
sdp-port-range-min=10000
sdp-port-range-max=20000
```

Подготовьте TLS-сертификаты в `/etc/flexisip/tls/`.

## Запуск контейнера

```bash
sudo docker run -d --name xmobile-flexisip --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  <flexisip-image:2.6.x>
```

Порты при host network: `5060/tcp`, `5061/tcp`, RTP MediaRelay `10000-20000/udp`. Образ pin **2.6.x**.

## Проверка

```bash
sudo docker logs xmobile-flexisip 2>&1 | tail -n 50
# ожидать старт Agent / Listening, без fatal SOCI
```

## checkCommand (installer)

```bash
docker ps --format '{{.Names}}' 2>/dev/null | grep -q xmobile-flexisip || systemctl is-active --quiet flexisip
```

Exit code 0 — Flexisip работает (контейнер `xmobile-flexisip` или systemd-сервис), шаг можно пропустить.

> **Примечание:** Если Flexisip уже установлен (контейнер или systemd) — не перезаписывайте конфиг без бэкапа; проверьте `flexisip.conf` и перезапустите только при изменении:
> ```bash
> sudo cp /etc/flexisip/flexisip.conf /etc/flexisip/flexisip.conf.bak
> # ... вносите изменения ...
> sudo systemctl restart flexisip
> ```
