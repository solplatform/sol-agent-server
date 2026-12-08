# Как починили: новая E2E-комната не отправлялась (регресс linphone-sdk 5.6.0-alpha.74)

**Дата:** 2026-09-09
**Статус:** починено — в `gradle/libs.versions.toml` версия `linphone-sdk-android` зафиксирована на
**known-good `5.6.0-alpha.64+2de96c4358`** (maven pipelines/117315). Плавающая `"5.6.+"` **запрещена** (см. § Правило).

---

## Симптом

Same-domain E2E FlexisipChat на Германии (`solsip.com`): **новая** 1:1-комната создаётся
(сервер: INVITE/factory, SUBSCRIBE → `Active`, full-state NOTIFY, всё `200`), но **ни одно
сообщение не уходит**: в UI «часы», в logcat:

```text
[Send Message In Conversation ViewModel] Sending message
Conference (<…conf-id=…>) cannot yet send messages:
Chat message … : moving from Idle to Queued
…
Delaying sending of message … in an encrypted chat room because the
subscription is still underway and the encryption engine requires it
…
W SolSIP: Background task [Subscribe/notify of full state conference] is now expiring
```

MESSAGE на прокси **не приходит вообще**; до LIME-HTTP дело тоже не доходит
(запросов `lime-server.php` нет) — клиент застревает до шифрования.
Старые (уже созданные) комнаты продолжают работать; новая комната — никогда.

## Что НЕ было причиной (проверено по докам/логам)

- **Сервер Германии / trusted-hosts / Digest.** Конфиг соответствует канону
  `INTER_DOMAIN.md` / `PRIVATE_HOST_DOC.md` / `LAB_IM_TEST.md`
  (`filter=request.method == 'REGISTER'`, GRUU, trusted-hosts нет). A/B: **старая сборка
  XMobile** (`alpha.64`) на том же узле Германии, same-domain `solsip.com` → новая комната
  и отправка **работают**.
- **Механизм резолва каталога.** `catalog.hosts` применён на телефонах
  (`[Catalog DNS Hosts] applied … solsip.com=152.53.150.194`), LIME-URL логический,
  `addr`/`maddr` в настройках нет (`NO_HACKS.md`).
- **Наш код чат-ядра.** `OneToOneChatRoomHelper`, `DomainCatalogController`,
  `LimeEndpointResolver`, `ConferenceFactoryDefaults`, `DismissedChatRoomStore`
  между known-good сборкой (05–06.09) и текущим master **не менялись** (git diff пуст).

## Корень: плавающая зависимость + регресс в alpha.74

В `gradle/libs.versions.toml` стояло `linphone = "5.6.+"` — каждая сборка тянула **самый
свежий** `5.6.0-alpha.*` из maven Belledonne
(`https://download.linphone.org/maven_repository/org/linphone/linphone-sdk-android/`).

| Версия в APK | SDK | Результат |
|---|---|---|
| XMobile 6.3.0 (сборка 06.09), SolSIP до 16:33 09.09 | `5.6.0-alpha.64+2de96c4358` (pipelines/117315) | ✅ новые E2E-комнаты создаются и отправляются |
| SolSIP alpha.74 (сборка 09.09) | `5.6.0-alpha.74+e81d684a28` (pipelines/118206, опубликован 09.09 01:24 UTC) | ❌ новая комната — сообщение навсегда Queued; + нативный краш `lime::X3DHi<C255>::process_response` (V2111) |

Вывод: регресс внесён **нативным SDK** `alpha.74` (подписка/full-state новой E2E-комнаты
не доводится до «ready to send»), а не нашим кодом или сервером.

## Фикс

```toml
# gradle/libs.versions.toml
# ПИН known-good. НЕ менять на "5.6.+" / свежий alpha без теста создания НОВОЙ E2E-комнаты.
linphone = "5.6.0-alpha.64+2de96c4358"
```

Пересборка бренда:

```powershell
.\scripts\build-apk.ps1 -Brand solsip -Release
```

## Проверка

1. `adb install -r` нового APK на устройства.
2. Удалить старый 1:1 чат на обоих телефонах (или создать новую комнату с нового чата).
3. Отправить **в обе стороны** (`100@solsip ↔ 101@solsip`) — обе доставки `Delivered`.
4. В логах сервера: MESSAGE доходит до `conference-focus@solsip.com`, `200 Ok`.
5. Логи клиента: `Chat message … moving from InProgress to Delivered` (без «cannot yet send
   messages» / «subscription is still underway»).

## Правило на будущее

- **Не использовать плавающие версии** нативного SDK (`"5.6.+"`, `"5.6.+<something>"`).
  Версия в `gradle/libs.versions.toml` — всегда **точная** строка maven-артефакта.
- При апгрейде SDK (в т.ч. `alpha.X` → `alpha.Y`) **обязательно** прогонять создание
  **новой** E2E-комнаты в обе стороны на стенде (не только отправку в существующей комнате
  и не только Basic IM).
- Диагностика «часы/Queued + `Subscribe/notify of full state conference … expiring`»:
  сверять **SDK в APK** (`logcat … user-agent=…LinphoneSDK/5.6.0-alpha.…`) с known-good
  и смотреть A/B старой сборкой, прежде чем трогать сервер/trusted-hosts/каталог.

## Связанные документы

- `gradle/libs.versions.toml` — пин версии SDK.
- [SAME_DOMAIN_CHAT_FIX.md](SAME_DOMAIN_CHAT_FIX.md) — baseline same-domain E2E (GRUU, LIME, factory).
- [LAB_DEVICE_TESTING.md](LAB_DEVICE_TESTING.md) — таблица симптомов чата (добавлена строка про SDK).
- Сервер: [PRIVATE_HOST_DOC.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/PRIVATE_HOST_DOC.md),
  [FLEXISIP_CHAT_LIME.md](https://github.com/xrpchange/xmobile-flexisip/blob/main/docs/FLEXISIP_CHAT_LIME.md).
