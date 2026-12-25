# Flexisip Quick Start — installation plan step by step

Краткие команды для подъёма обменника: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), xmobile-admin, Conference (группы и Встречи), LIME (E2E-шифрование). Проверено на Ubuntu и Debian. Плейсхолдеры: `<domain>`, `<public-ip>`, `<private-ip>` (только режим `nat`), `<server-mode>` (`vps`/`nat`), `<flexisip-password>`, `<admin-password>`.

Каждый шаг — отдельный самодостаточный файл для RAG.

## Шаги установки

| # | Шаг | Файл |
|---|-----|------|
| 1 | Подготовка сервера (Docker, пакеты) | [01-prepare.md](quickstart/01-prepare.md) |
| 1.1 | Docker (Debian 11) | [01-1a](quickstart/01-1a-docker-eol.md), [01-1b](quickstart/01-1b-docker-key.md), [01-1c](quickstart/01-1c-docker-repo.md), [01-1d](quickstart/01-1d-docker-install.md) |
| 1.2 | Go (для сборки xmobile-admin) | [01-2-go.md](quickstart/01-2-go.md) |
| 2 | MySQL — БД и пользователи | [02-mysql.md](quickstart/02-mysql.md) |
| 3 | Redis (Registrar) | [03-redis.md](quickstart/03-redis.md) |
| 4 | Flexisip proxy | [04-flexisip.md](quickstart/04-flexisip.md) |
| 4.1 | TLS-сертификат (Certbot + Nginx) | [04-1d-tls-certbot.md](quickstart/04-1d-tls-certbot.md) |
| 4.2 | TLS в flexisip.conf | [04-1e-tls-flexisip-config.md](quickstart/04-1e-tls-flexisip-config.md) |
| 5 | Coturn (STUN/TURN; режим VPS/NAT) | [05-coturn.md](quickstart/05-coturn.md) |
| 6 | xmobile-admin (сборка, systemd) | [06-xmobile-admin.md](quickstart/06-xmobile-admin.md) |
| 6.1 | Geo БД Sypex (SxGeoCity.dat) | [06-1-geo.md](quickstart/06-1-geo.md) |
| 6.2 | TLS для xmobile-admin (:8092) | [06-2a-admin-tls.md](quickstart/06-2a-admin-tls.md) |
| 6.2 | Root admin (логин admin) | [06-3b-admin-user.md](quickstart/06-3b-admin-user.md) |
| 7 | Push (FCM) — JSON в tmpfs | [07-push.md](quickstart/07-push.md) |
| 8 | Сеть (firewall, DNS), порты и клиент | [08-verify.md](quickstart/08-verify.md) |
| 8.0 | Firewall (UFW) | [08-0-firewall.md](quickstart/08-0-firewall.md) |
| 8.1 | Клиент XMobile (Android) | [08-6-client-app.md](quickstart/08-6-client-app.md) |
| 8.2 | Проверка поднятого сервера | [08-7-server-check.md](quickstart/08-7-server-check.md) |
| 9 | Chat: Conference (группы, Встречи) + LIME (E2E) | [09-chat.md](quickstart/09-chat.md) |

## checkCommand (installer)

Каждый шаг содержит `checkCommand` — универсальную команду для проверки, выполнен ли шаг.

**Принцип работы:**

- `checkCommand` проверяет, что компонент уже есть (любым способом — пакет, контейнер, systemd, процесс, HTTP-ответ).
- Если `exitCode == 0` — шаг пропускается (`skipped`, «Уже установлено»).
- Если `exitCode != 0` — шаг выполняется.

**Installer не должен ломать уже установленное:**

- Не ставить `docker-ce` поверх `docker.io` (конфликт пакетов).
- Не перезаписывать конфиги без бэкапа.
- Не дублировать пользователей/БД (использовать `IF NOT EXISTS`).
- Не запускать новый контейнер, если компонент уже работает.

## После установки

Установщик выдаёт приглашение через RAG (`quickstart/08-6-client-app.md`):

Установите: https://solplatform.github.io/#apps

Данные для регистрации:
Логин: admin
Пароль: <admin-password>
Домен: <domain>

Остальные параметры оставьте по умолчанию.

Пароль можно будет потом сменить: «Настройки аккаунта → Расширенные настройки → Сменить пароль».

После выполнения всех шагов проверьте:

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
redis-cli ping
mysql -u flexisip -p'<flexisip-password>' -e "SELECT COUNT(*) FROM accounts;" xmobile_sip
test -s /dev/shm/firebase-service-account.json && echo firebase_ok
ss -tlnp | grep -E '5060|5061|8092'
```

Логи и проверка поднятого сервера — [quickstart/08-7-server-check.md](quickstart/08-7-server-check.md).

REGISTER с клиента (Domain = `<domain>`, Proxy пусто) → same-domain звонок → swipe+push.

## Удаление и обновление

В установщике у каждого шага есть кнопки «Обновить» (принудительный повтор команд шага) и «Удалить» (команды из `quickstart/uninstall/NN-*.md` с подтверждением).
