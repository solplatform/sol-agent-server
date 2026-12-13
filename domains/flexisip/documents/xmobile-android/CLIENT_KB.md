# XMobile (Android) — клиентская база знаний

> Продуктовое поведение приложения: логин, каталог, TLS, медиа, файлы, антиспам, перевод, контакты.
> Серверная сторона: `FLEXISIP_KB.md`, `installation.md`. SDK/патчи: `CLIENT_SDK.md`.

---

## 1. NO_HACKS (обязательное правило)

Никаких **скрытых** подмен сети, proxy, transport, realm, NAT в коде.

| Запрещено | Разрешено |
|-----------|-----------|
| Автозаполнение Proxy / Outbound IP «ради связи» | Proxy/Outbound **пустые**, пока пользователь сам не заполнил |
| Force TCP/TLS поверх выбора в UI | Сохранять выбранный transport аккаунта |
| Смена Domain/Proxy по Wi‑Fi/SSID | Domain = имя каталога или явный IP, который ввёл пользователь |
| Domain = LAN IP «для lab» | Обход hairpin — **ручной** полный VPN на телефоне, не код |
| Тихие fallback URL / второй прокси | Нет связи → чинить сервер/сеть/сертификаты или спросить |

STUN/ICE/TURN по каталогу при логине — **продуктовое** правило, не хак Proxy.

---

## 2. Логин и Domain

| Поле | Значение |
|------|----------|
| **Domain** | имя из каталога **или** (lab) явный публичный IP узла |
| **Proxy / Outbound** | пусто |
| **Transport** | выбор пользователя (TCP или TLS) |

**Каталог:** `GET /v1/resolve` → identity остаётся именем; SIP/STUN → `primary_external_ip`.  
Не менять Domain у уже созданного аккаунта «на лету» — удалить и войти заново.

Lab: телефон в той же LAN, что сервер, а Domain = WAN IP → **hairpin**. Кривой loopback на роутере даёт peer = адрес роутера → регистрация может «зеленеть», дозвон нет. Обход: **полный VPN** на телефоне (весь трафик, включая SIP и STUN). Split-tunnel не лечит. Domain/Proxy на LAN IP **не** ставить.

---

## 3. Каталог: TLS и hop

- Leaf Flexisip: только **DNS SAN** псевдо-домена, **не IP**.
- Клиентский trust: root CA каталога в asset APK → `Core.rootCa` при старте.
- TLS hop **всегда**: `sip:<domain>;transport=tls;maddr=<ip>` — имя для CN/SAN, `maddr` для TCP.  
  **Запрещено** `sip:<ip>;transport=tls` → CN-mismatch.
- TCP hop: `sip:<ip>` (без maddr).
- LIME HTTPS: URL из каталога как есть; SDK сам дописывает `;maddr=` в **path** HTTP (не в host).

Код hop: `SipRegistrarDefaults.createCatalogHopAddress`.

---

## 4. Primary / backup (failover)

`GET /v1/resolve` → primary + backup + `calls_prefer` одним JSON.

| | Primary OK | Primary down |
|---|---|---|
| REGISTER / IM | primary | temporary registrar = backup (`domain+maddr`) |
| Same-domain call | обычный hop | тот же (registrar уже backup) |
| Cross-domain call | route → primary callee | route → **reachable backup** callee |

**Зачем REGISTER на backup:** Contact/`fs-conn-id` привязан к инстансу Flexisip. Voice-only route на backup при Contact только на primary → **503**.

Аварийный режим нельзя держать долго: пока primary TCP down — рефреш каталога не реже **раз в минуту**; после звонка через backup — probe через ~60 с. Primary снова отвечает → сброс backup routes.

---

## 5. STUN / ICE / TURN

При логине и старте приложения:

- STUN + ICE + TURN = **home**-обменник (домен каталога → IP).
- TURN credentials в APK **нет** (lab: server `no-auth`).
- Cross-domain: SIP INVITE → IP **callee**-обменника; STUN/TURN остаётся **home**.
- Default ICE candidate = **host** (`dont_default_to_stun_candidates`), relay = fallback.
- `turn_enabled=false` у домена в каталоге → нет relay → типичный «дозвон есть, звука нет».

---

## 6. File transfer (клиент)

- URL **только** из каталога: `file_transfer_server_url` → обычно `https://<domain>/file-transfer/hft.php`.
- Dial через catalog hosts (IP + SNI=domain), как LIME.
- Запрещены захардкоженные upstream (`files.linphone.org`) и устаревшие relay path — санитайзер чистит при старте Core.
- Лимит/TTL/realm — на сервере (50 МБ, 7 суток, `AUTH_REALM` = domain).
- «Поделиться логами»: тот же hft URL; пустой auth POST должен давать **204**, иначе SDK не выгружает файл.

---

## 7. Антиспам (клиент)

Классификатор: **ЧС → книга → серверный тег → дефолты** → `BLOCKED | TRUSTED | UNKNOWN_VERIFIED | UNKNOWN`.  
Правила привязаны к **аккаунту-получателю** (local address звонка/комнаты), не к «выбранному» в UI.

| Настройка (per-account) | Дефолт | Эффект |
|-------------------------|--------|--------|
| Фильтр звонков (A) | ВКЛ | не-контакт звонит; на экране — «В чёрный список» |
| Жёсткий автоотказ (B) | ВЫКЛ | авто-отклонение + тихое «Пропущен звонок неизвестного» → В контакты / В ЧС |
| Совсем жёсткий | ВЫКЛ | вместе с B — без уведомлений |
| Тихие сообщения от незнакомых | ВКЛ | только **1:1**; группы не глушатся |
| Удалять непрочитанные от незнакомых | 30 дней | только **1:1** |

**ЧС** — общий на приложение (все аккаунты устройства).  
**Группы:** только ЧС; «не из контактов» / тишина / автоудаление на группы **не** распространяются (участника добавляют осознанно).  
Серверный заголовок `P-XMobile-Verified` в клиенте — пока **не** читается.

Хранение настроек: EncryptedSharedPreferences (AES256).

**Перевод звонка + антиспам:** цель видит входящий от **трансферата**. Если у цели B/ЧС — мгновенный 603, источник перевода «кнопка не работает». Для проверки: на цели выключить B или добавить трансферата в контакты.

---

## 8. Перевод звонка (UI)

| Выбор | Тип | SDK |
|-------|-----|-----|
| Другой активный вызов | attended | `transferToAnother` |
| Контакт из списка | blind | `transferTo` |

Механизм: REFER текущему собеседнику → тот звонит цели → NOTIFY. Конференция **не** создаётся.

Тосты: «Вызов переводится» → успех / неудача / через 60 с «подтверждения нет» (watchdog, если трансферат молчит).

Диагностика: REFER+202 на proxy → INVITE трансферата к цели → ответ цели (в т.ч. 603 антиспам).

---

## 9. Контакты: одно место хранения

Два источника: системная книга (`Native address-book`, `nativeUri`) и локальная (`Linphone address-book`).

**Инвариант:** контакт хранится **ровно в одном** месте; в списке — один раз.

- Редактор **только встроенный** (не системный `ACTION_EDIT`).
- Тумблер «Сохранить в системные контакты» при создании и правке.
- Создание + тумблер ВКЛ → только ContactsProvider (локальный друг появится после sync).
- Создание + ВЫКЛ → только Linphone book.
- Правка native + ВЫКЛ → подтверждение → сначала копия в Linphone book, потом удаление системной записи (чтобы «Отмена» не теряла контакт).
- Перед insert — поиск по SIP/номеру → update, не дубль.
- Дефолт тумблера при создании: **выкл**.

Не использовать полный clear prefs для «сброса» — сотрёт аккаунты/чаты.

---

## 10. Быстрая диагностика клиента

| Симптом | Куда смотреть |
|---------|----------------|
| REGISTER 503 на lab Wi‑Fi | hairpin; полный VPN; не Proxy→LAN |
| TLS handshake CN-mismatch | hop = domain+maddr, не bare IP |
| Дозвон есть, звука нет | `turn_enabled`, ICE relay, home Coturn |
| Файлы 404/401 | URL из каталога; AUTH_REALM на сервере |
| Новая E2E-комната «часы» | версия linphone-sdk в APK (`CLIENT_SDK.md`) |
| Перевод «не работает» | антиспам на **цели**; REFER/INVITE в логах |
| Дубли контактов | тумблер + insert без dedup (см. §9) |
