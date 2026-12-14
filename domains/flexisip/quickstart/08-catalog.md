# Шаг 8: Каталог и дымовая проверка портов

Installation step 8 of 8 for Flexisip exchange node: catalog and port verification. This is step 8 of 8. Installation plan step by step.
Проверка каталога DNS и всех портов сервисов.

## Каталог DNS

В каталоге для `<domain>` должны быть:
- `primary_external_ip`
- `turn_enabled=true`
- `lime_server_url`
- `ours/active`

Проверка через API каталога:

```bash
curl -s https://<catalog>/v1/resolve?domain=<domain> | grep primary_external_ip
```

## Проверка портов

```bash
ss -tlnp | grep -E '5060|5061|8092' || true
ss -ulnp | grep -E '3478|5060' || true
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis' || true
```

## Полный чеклист после установки

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
redis-cli ping
mysql -u flexisip -p'<flexisip-password>' -e "SELECT COUNT(*) FROM accounts;" xmobile_sip
test -s /dev/shm/firebase-service-account.json && echo firebase_ok
ss -tlnp | grep -E '5060|5061|8092'
```

## Дальше

REGISTER с клиента (Domain = имя каталога, Proxy пусто) → same-domain звонок → swipe+push.

## checkCommand (installer)

```bash
curl -sf "https://<catalog>/v1/resolve?domain=<domain>" 2>/dev/null | grep -q primary_external_ip
```

Exit code 0 — каталог возвращает `primary_external_ip`, шаг можно пропустить.

> **Примечание:** Если домен уже зарегистрирован в каталоге — не перезаписывайте; проверьте поля `primary_external_ip`, `turn_enabled`, `lime_server_url`:
> ```bash
> curl -s "https://<catalog>/v1/resolve?domain=<domain>" | python3 -m json.tool
> ```
