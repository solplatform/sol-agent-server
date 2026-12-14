# Шаг 7: Push (FCM) — JSON в tmpfs

Получение Firebase ключа и настройка Push-модуля Flexisip.

## Получение ключа

Ключ **не** на постоянный диск: при boot — fetch в `/dev/shm`, затем Flexisip.

```bash
# после того как Admin и каталог отдают firebase-key:
DOMAIN=<domain>
TARGET=/dev/shm/firebase-service-account.json
curl -sf -m 10 -H "X-Access-Hash: <hash>" \
  "${ADMIN_URL}/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
chmod 600 "$TARGET"
test -s "$TARGET" && echo ok
```

## Настройка Flexisip

Oneshot `flexisip-fetch-firebase.service` с `Requires=` до старта Flexisip.

В `flexisip.conf`:

```ini
[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/dev/shm/firebase-service-account.json
```

На хосте: `pip3 install google-auth`. Docker-Flexisip: bind-mount файла из `/dev/shm`.

## Проверка

```bash
test -s /dev/shm/firebase-service-account.json && echo ok
```

## checkCommand (installer)

```bash
test -s /dev/shm/firebase-service-account.json
```

Exit code 0 — файл ключа существует и не пустой, шаг можно пропустить.
