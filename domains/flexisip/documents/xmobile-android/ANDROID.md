# XMobile → Flexisip (логин)

Карта доков: [README.md](README.md). Фон без push: [BACKGROUND_CALLS.md](BACKGROUND_CALLS.md). Сервер/STUN: [xmobile-flexisip](https://github.com/xrpchange/xmobile-flexisip).

## Domain на телефоне

**Вариант A (каталог):** Domain = имя из `xmobile-dns` (например `x.com`), Proxy пусто. Приложение делает `GET https://dns.PLACEHOLDER_PROD_SERVER/v1/resolve`, identity остаётся именем, SIP/STUN → `primary_external_ip`.

**Вариант B (lab IP напрямую):** Domain = **`195.46.191.38`**, Proxy пусто (как раньше).

| | |
|---|---|
| Domain | каталог-имя **или** `195.46.191.38` |
| Proxy | пусто |
| Transport | **TCP** |
| STUN | = primary IP узла (каталог) или = Domain (если ввели IP) |

Имя `sip.xrp1` на телефоне не резолвится — либо каталог, либо публичный IP выше.

## Лабораторные аккаунты

Пароли = username. HA1 в **xmobile-flexisip** `deploy/users.db.txt`. Digest realm = From-domain (`x.com` или `195.46.191.38`).

| | Телефон A | Телефон B |
|---|---|---|
| Username | `100` | `101` |
| Password | `100` | `101` |
| Domain | `x.com` (каталог) **или** `195.46.191.38` | то же |
| Transport | TCP | TCP |
| Типичная сеть | lab Wi‑Fi (см. ниже) | Билайн / другая «улица» |

Не менять Domain у уже созданного аккаунта «на лету». Удалить и войти заново.

Набор: `101` или `sip:101@x.com` / `sip:101@195.46.191.38`.

## Lab Wi‑Fi + NAT loopback (важно при настройке)

**Вопрос при настройке lab:** телефон в той же LAN, что и Flexisip (`PLACEHOLDER_DEV_LAN_IP`), а Domain = публичный **`195.46.191.38`**. Клиент ходит на WAN‑IP роутера → **NAT loopback / hairpin**.

На Asus lab (RT‑N12E / RT‑N11P, DMZ → xrp1) loopback **кривой**: до Flexisip peer доходит как **`192.168.1.1`**, не IP телефона. Итог — регистрация может «зеленеть», а **дозвон 101↔100 нет** (INVITE → 503/408, залипание TCP `Send-Q`). SIP ALG (Passthrough) на роутере лучше **выключить**; отдельного нормального «NAT Loopback» в UI этой модели нет.

**Рабочий обход (проверено):** на телефоне в lab Wi‑Fi включить **полный VPN** (весь трафик, в т.ч. к `195.46.191.38` — SIP **и** STUN). Тогда путь «с улицы», без hairpin — как у 101 на Билайне. После включения VPN: закрыть/открыть XMobile → дождаться регистрации → звонок.

- Split‑туннель, где `195.46.191.38` остаётся через Wi‑Fi — **не** лечит.
- Domain / Proxy **не** менять на LAN IP ([NO_HACKS.md](NO_HACKS.md)).
- Подробнее (сервер): [FLEXISIP.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/FLEXISIP.md), [STUN_NAT.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/STUN_NAT.md).

## STUN / TURN / ICE

При логине и при каждом старте приложения: **STUN + ICE + TURN** = **primary IP home-обменника** (каталог). Coturn UDP 3478 + relay 49152–49252 на том же узле. **Без логина/пароля в APK** (сервер `no-auth`, lab).

Междоменно: SIP INVITE на IP callee-обменника; STUN/TURN остаётся на home. Подробно: [INTER_DOMAIN_CALLS.md](INTER_DOMAIN_CALLS.md), сервер [STUN_NAT.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/STUN_NAT.md).

Lab без VPN на Wi‑Fi: hairpin портит srflx (`.1`) — полный VPN на телефоне. `sip.use_rport=0` — Contact на LAN IP телефона.

## В приложении

Ассистент — third-party SIP, транспорт по умолчанию TCP. После смены APK: Transport → TCP, дождаться зелёной регистрации.

Если регистрация падает каждую минуту — Flexisip на xrp1 не запущен: [FLEXISIP.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/FLEXISIP.md).
