# SDK-патч №2: SIGSEGV в LIME-колбэке (отправка E2E-сообщения на внешний домен)

**Статус:** патч написан и применён к SDK-дереву на xrp1, идёт пересборка артефакта.
**Устройство-репро:** vivo V2111 (`3404824159001E4`), Android 12, аккаунт `001@solsip.com`,
приложение SolSIP 6.3.0-solsip, SDK `5.6.0-alpha.64+2de96c4358` (ревизия `2de96c4358`).

## Симптом

При отправке E2E-сообщения контакту на **внешнем домене** (`sip:admin@sip.PLACEHOLDER_PROD_SERVER` — домен
не из нашего каталога, у получателя нет пригодного X3DH key bundle) приложение падает.
Kotlin-исключения нет — падение нативное, 2026-09-11 16:03:41.

## Доказательства

`logcat -b crash` (tombstone):

```
Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0 in tid 22414 (Core Thread)
Cause: null pointer dereference
#00 liblinphone.so  LimeX3dhEncryptionEngine::processOutgoingMessage(...)::$_0::operator()(lime::CallbackReturn, std::string)
                    liblinphone/src/chat/encryption/lime-x3dh-encryption-engine.cpp:476
#01 liblinphone.so  std::function<void (lime::CallbackReturn, std::string)>::operator()
#02 liblinphone.so  lime::X3DHi<lime::C255>::process_response(...)            (lime_x3dh.cpp:568)
#03 liblinphone.so  ... postToX3DHServer()::lambda
#05 liblinphone.so  LinphonePrivate::HttpRequest::processResponse(...)
#11 liblinphone.so  LinphonePrivate::Core::iterate()
```

Кадры разобраны `llvm-addr2line` по **unstripped** `install-arm64/lib/liblinphone.so`; Build ID
собранной библиотеки совпал с tombstone: `135da89dc224e28b9bb5d624ab69c397b0306107`.

Лог приложения (тот же момент):

```
16:03:40:420 [lime] Request X3DH keys for device sip:admin@sip.PLACEHOLDER_PROD_SERVER;gr=urn:uuid:3ccdfe74-...
16:03:41:030 ChatRoom [(sip:conference-focus@solsip.com;conf-id=...)] state changed to: Deleted
16:03:41:042 [lime] X3DH Peer Bundles message holds 1 key bundles
16:03:41:043 [LIME] operation failed: All recipients failed to provide a key bundle
16:03:41:043 ERROR Unable to get valid chat room instance for chat message 0xb40000710710e1b0
16:03:41:044 Fatal signal 11 (SIGSEGV), fault addr 0x0  (Core Thread)
```

## Причина (в SDK, не в коде приложения)

`LimeX3dhEncryptionEngine::processOutgoingMessage()` передаёт в `limeManager->encrypt()`
**асинхронный** колбэк. Лямбда захватывает `message`, но не чат-комнату и не конференцию, а в обоих
ветвях заново достаёт комнату через `message->getChatRoom()` — который возвращает `nullptr`, если
комната уже удалена (в логе видно: комната перешла в `Deleted` **до** прихода ответа LIME, и SDK сам
пишет `Unable to get valid chat room instance`). Ветка ошибки после этого делает

```cpp
message->getChatRoom()->getConference()->getMe()->getAddress()
```

без проверок → разыменование NULL. Дополнительно `ChatRoom::getConference()` сам по себе может быть
`nullptr` (в 1:1-комнате конференции нет — вызывающий код это учитывает: `if (conference)`, строка 317).
В success-ветке та же проблема: `message->getChatRoom()->getCore()`.

То есть: LIME упал на «All recipients failed to provide a key bundle», комната за это время была
удалена/пересоздана клиентом, и обработчик ошибки уронил процесс вместо того, чтобы пометить
сообщение как недоставленное.

## Патч

Скрипт: [`scripts/sdk-patches/lime-callback-chatroom-guard.py`](../scripts/sdk-patches/lime-callback-chatroom-guard.py)
(идемпотентный, маркер `LIME-CALLBACK-GUARD`, падает с явной ошибкой, если анкоры не найдены).

| Файл | Правка |
|---|---|
| `liblinphone/src/chat/encryption/lime-x3dh-encryption-engine.cpp` | в начале LIME-колбэка: один раз берём `message->getChatRoom()`, при `nullptr` — предупреждение и выход с `Result::Error` |
| тот же файл | ветка ошибки: `setParticipantState(...)` только если у комнаты есть конференция с адресом локального участника |

Аналогичные «async-callback-after-destruction» правки ищите в
[SDK_PATCH_ICE_CRASH.md](SDK_PATCH_ICE_CRASH.md) (там тот же класс ошибки в ICE/STUN).

## Сборка и проверка

```bash
export ANDROID_NDK_HOME=~/backup-xrp1-sdk/tools/android-ndk-r27c
python3 ~/backup-xrp1-sdk/lime-callback-chatroom-guard.py ~/backup-xrp1-sdk/src/linphone-sdk
cmake --build ~/backup-xrp1-sdk/build-arm64 --target install -j 3   # и build-armv7
```

Дальше как в [SDK_PATCH_ICE_CRASH.md](SDK_PATCH_ICE_CRASH.md): `llvm-strip` →
`scripts/sdk-patches/make-local-sdk-aar.ps1` → `gradlew :app:assembleSolsipDebug -PLinphoneSdkBuildDir=…`.

Регресс-чеклист:

- [ ] Отправка E2E-сообщения на `sip:admin@sip.PLACEHOLDER_PROD_SERVER` (внешний домен, нет key bundle) —
      сообщение помечается `NotDelivered`, приложения не падает; в логе
      `[LIME] no conference in the chat room, cannot mark the message as not delivered`
      или `[LIME] chat room is gone, dropping the encryption result`.
- [ ] Групповой E2E-чат (каталог-домены) — доставка и расшифровка без изменений.
- [ ] Grep `LIME-CALLBACK-GUARD` в маркере артефакта (как для патча №1).

## Откат

Скрипт патча идемпотентен и не трогает репозиторий приложения; откат — вернуть SDK-дерево из
`archives/` (см. `README.md` на xrp1) и пересобрать.
