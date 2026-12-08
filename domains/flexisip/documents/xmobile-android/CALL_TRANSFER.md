# Перевод звонка — как работает и что видит пользователь

**Дата:** 2026-09-12
**Статус:** обратная связь + watchdog в debug-сборке `solsip` (`6.3.0-solsip`, MD5 `16d62a8b31140fbb4ed96c9703f6ccc4`), установлено на lab (Moto `100@solsip.com`, Huawei `101@solsip.com`).

## Пути перевода в UI

Экран звонка → **«Перевод звонка»** → `TransferCallFragment`. На экране два списка, и они делают **разные** вещи:

| Что выбирает пользователь | Тип | Код |
|---|---|---|
| строка в разделе **«Текущие вызовы»** (другой активный/удерживаемый вызов) | **attended** | `CurrentCallViewModel.attendedTransferCallTo()` → `Call.transferToAnother(destCall)` |
| **контакт/подсказка** из общего списка | **blind** | `blindTransferCallTo()` → `Call.transferTo(address)` |

Дальше оба варианта работают через REFER (SDK: `CallSession::transfer(Address)` → `refer(addr)`, `transfer(destSession)` → `referWithReplaces(dest)`; конференцию SDK при переводе **не** создаёт):

1. приложение шлёт `REFER` текущему собеседнику (трансферату) с `Refer-To: <цель>`;
2. сервер (Flexisip) прозрачно пересылает REFER; трансферат отвечает `202 Accepted`;
3. трансферат **держит** исходный вызов и сам звонит цели;
4. когда его новый вызов соединяется, он присылает NOTIFY, и у нас приходит `onTransferStateChanged(Connected)`.

## Обратная связь (то, что видит пользователь)

| Событие | Тост |
|---|---|
| REFER ушёл (`OutgoingInit/Progress/Ringing…`) или SDK вернул 0 на `transferTo` | зелёный **«Вызов переводится»** (`transferInProgressEvent`) |
| новый вызов трансферата соединился (`Connected`) | зелёный **«Звонок успешно переведён»** (`transferSuccessfulEvent`) |
| REFER не удалось отправить (`transferTo/transferToAnother != 0`) | красный **«Перевод вызова не удался!»** (`transferFailedEvent`) |
| вызов трансферата завершился, так и не соединившись (`End/Error/Released`) | красный **«Перевод вызова не удался!»** (`transferFailedEvent`) |
| **60 с** без отчёта от трансферата | синий **«Перевод отправлен, подтверждения нет — проверьте, ответил ли абонент»** (`transferNoResultEvent`) |

Что изменилось 2026-09-12:
- успех теперь показывается **и на экране звонка** (`CallActivity`), раньше он ждал `Connected` в `CoreContext` и был виден только на главном экране;
- появился **watchdog 60 с** (`CurrentCallViewModel.TRANSFER_RESULT_TIMEOUT_MS`): некоторые трансфераты вообще не присылают NOTIFY, и раньше пользователь не получал ни успеха, ни ошибки — теперь получает честное «подтверждения нет»;
- «завершение уже переведённого вызова» больше **не** выдаётся за ошибку (флаг `transferResultReported`);
- attended-перевод теперь тоже показывает отказ, если `transferToAnother` вернул ошибку (раньше это было только у blind).

## Почему это понадобилось (инцидент 2026-09-12)

Lab-тест: Moto (`100@solsip.com`) в разговоре с `001@solsip.com`, перевод на контакт «Нина» (`101@solsip.com`).

```
12:47:22  [Transfer Call Fragment] Asking user confirmation before doing blind transfer of call with [Petr] to [Нина](sip:101@solsip.com)
12:47:25  REFER sip:001@solsip.com … / Refer-To: "Нина" <sip:101@solsip.com> / Referred-By: sip:100@solsip.com
12:47:25  REFER transaction [COMPLETED]                     ← 202 от сервера
12:47:26  [Core Context] Transferred call [sip:001@solsip.com] state changed [OutgoingProgress]
12:47:28  (на Huawei) Telecom: addCall(… RINGING …), через 152 мс setCallState RINGING -> DISCONNECTED,
          DisconnectCause [ Code: (REJECTED) ]             ← цель отклонила вызов программно
```

Сервер (Flexisip) в той же попытке: `REFER` принят `202`, затем `INVITE 001→101` → `603 Decline`. То есть **перевод работал**, а провал был на стороне цели: её **антиспам** молча отклонил входящий звонок от трансферата (`call.decline(Reason.Declined)` в `CoreContext.kt` = 603) — вызывающий не был у неё в контактах. И так как трансферат после этого не прислал NOTIFY, приложение-источник молчало: выглядело как «кнопка не работает».

## Грабля лабы: антиспам на телефоне-цели

- Отказ приходит **мгновенно** (150–200 мс) — это не человек, а `SpamClassifier` в режиме «жёсткий автоотказ» (`callFilterStrictMode`) либо запись в чёрном списке.
- Для проверки перевода: на телефоне-цели либо **отключить** «Жёсткий автоотказ» в «Защита от спама», либо **добавить в контакты** того, кто будет звонить после REFER (в примере — `001@solsip.com`).
- Штатный серверный механизм доверия (`P-XMobile-Verified`) в клиенте **пока не реализован** — см. [ANTISPAM_CLIENT.md](ANTISPAM_CLIENT.md).

## Как проверять на lab

```powershell
# логкат приложения (тег SolSIP):
adb -s <serial> logcat -v threadtime SolSIP:* AndroidRuntime:E |
  Select-String 'Transfer|REFER|Transferred call|Conference'
#   ожидаемо: [Transfer Call Fragment] Asking user confirmation…; Transferring (blind|attended) call to [ … ];
#             REFER … Refer-To …; [Core Context] Transferred call […] state changed […]
# далее тосты: «Вызов переводится» → «Звонок успешно переведён» (успех)
#              либо «Перевод вызова не удался!» (отказ/завершение без соединения)
#              либо «Перевод отправлен, подтверждения нет» (через 60 с молчания трансферата)
```

```bash
# сервер (Germany): REFER и последующий звонок трансферата к цели
ssh PLACEHOLDER_PROD_SERVER "sudo docker logs PLACEHOLDER_PROD_SERVER-flexisip --since 30m 2>&1 | grep -E 'REFER' | tail -n 20"
#   ожидаемо: Received/Sending SIP request REFER … → 202 Accepted, затем INVITE трансферата к цели
```

## Код и строки

| Файл | Что делает |
|---|---|
| `ui/call/fragment/TransferCallFragment.kt` | экран перевода: активные вызовы (attended) и контакты (blind), диалог подтверждения |
| `ui/call/viewmodel/CurrentCallViewModel.kt` | `blindTransferCallTo` / `attendedTransferCallTo`, `onTransferStateChanged`, watchdog, события `transferInProgress/Failed/Successful/NoResult` |
| `ui/call/CallActivity.kt` | показ тостов по событиям (зелёный/красный/синий) |
| `core/CoreContext.kt` | глобальный тост об успехе (`Connected`) + анти-спам guard входящих |

Строки: `call_transfer_in_progress_toast`, `call_transfer_successful_toast`, `call_transfer_failed_toast`, **новая** `call_transfer_no_result_toast` (добавлена в `values`, `ru`, `de`, `fr`, `it`, `nl`, `pt-rBR`, `cs`, `sk`, `uk`, `zh-rCN`; для `values-lo` действует фолбэк на английский).

## Соглашения / НЕ делать

- Не «чинить» провал перевода созданием конференции: конференция при переводе не участвует, а «беседа» — это отдельное действие (создание конференции через `conference-factory`), путать их нельзя.
- Не убирать `Refer-To`/`Referred-By`: это и есть весь механизм перевода.
- Не считать провал перевода ошибкой сети, пока не посмотрены: (1) REFER+202 на сервере, (2) `INVITE` трансферата к цели и его ответ (403/486/603…), (3) антиспам на цели.


