# Catalog primary + backup (failover)

> **Инфра:** домен **`solsip.com`** / **`sip.PLACEHOLDER_PROD_SERVER`** — **внешний рынок** (каталог → хостинг). Home `x.com` / xrp — внутренняя песочница ([HOSTING_POLICY](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/HOSTING_POLICY.md)).

Канон API: [xmobile-dns CLIENT.md](https://github.com/xrpchange/xmobile-dns/blob/main/docs/CLIENT.md) / [API.md](https://github.com/xrpchange/xmobile-dns/blob/main/docs/API.md).  
Сервер lab: [xmobile-flexisip FLEXISIP.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/FLEXISIP.md).

## HARD REQUIREMENT (ops)

На **xrp1** при перезагрузке force-publish в каталог (`xmobile-dns-register-boot`). ~~Оба узла~~ — xrp2 больше нет.

## Один resolve

`GET /v1/resolve` отдаёт primary + backup + `calls_prefer` одним JSON. Клиент кэширует в `DomainCatalogEntry`.

## Поведение приложения

| | Primary OK | Primary down, backup OK |
|---|---|---|
| REGISTER / IM | primary | **temporary registrar = backup** (`domain+maddr`) |
| Исходящий звонок (same domain) | без backup route | тот же hop (registrar уже backup; иначе route) |
| Исходящий **cross-domain** | route → reachable primary hop callee | route → **reachable backup** hop callee (`applyRegistrarRouteIfNeeded`) |

**Зачем REGISTER на backup:** Contact/`fs-conn-id` привязан к инстансу Flexisip. Voice-only route на backup при Contact’е только на primary → **503**. После primary up клиент возвращает registrar на primary.

Общая MySQL для абонентов/админов (позже) не заменяет этот шаг — см. [MYSQL_ADMINS_AND_FAILOVER.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/MYSQL_ADMINS_AND_FAILOVER.md).

### TLS hop (обязательно, любой домен/сервер)

Leaf-сертификаты Flexisip: только **DNS** SAN псевдо-домена (не IP).  
Клиентский hop всегда через `SipRegistrarDefaults.createCatalogHopAddress`:

- TLS → `sip:<domain>;transport=tls;maddr=<reachable_ip>`
- TCP → `sip:<ip>` (без maddr)

Так primary registrar и backup call-route не зависят от IP в сертификате — новый узел/домен не требует «чинить SAN под LAN».

### Выход из аварийного маршрута (обязательно быстро)

Аварийный режим плохой — в нём нельзя застревать.

Пока **primary TCP недоступен**:

1. Каталог-рефреш не реже **раз в минуту** (`nextCheckDelayMinutes` → 1).
2. Каждый рефреш: `GET /v1/resolve` + TCP primary (internal → external).
3. После звонка через backup — дополнительный probe через **60 с**.

Как только primary снова отвечает по TCP → сброс backup routes, следующий звонок снова через primary.

Код: `DomainCatalogController.refreshAccountsIfNeeded` / `applyCallRouteHint` / `CoreContext.scheduleDomainCatalogRefresh`.

## Кто пишет в каталог

| Узел | `role` | Когда |
|---|---|---|
| xrp1 | `primary` | boot `--force` + watch + hourly |

Backup home для `x.com` **не используется** — [XRP2_POSTOR.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/XRP2_POSTOR.md).
