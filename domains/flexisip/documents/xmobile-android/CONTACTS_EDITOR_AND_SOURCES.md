# Контакты: встроенный редактор и источники хранения

**Статус:** поведение реализовано в коде (2026-09-11), Kotlin-компиляция `:app:compileSolsipDebugKotlin`
проходит; APK ещё нужно собрать и прогнать сценарии из §7 на lab-устройстве.

**Проблема:** правка контакта открывает системный (Android) редактор; в редакторе приложения поле
«Сохранить в системные контакты» работает только при **создании** контакта; контакты раздваиваются —
одна и та же персона оказывается и в локальной книге приложения, и в системной.

## 1. Два источника контактов (как сейчас)

| Источник | Как представлен в приложении | Ключи | Где в коде |
|---|---|---|---|
| Системная книга (Google / Exchange / «только телефон») | friend list `Native address-book`, у друга заполнен `nativeUri` | `refKey` = Android `contact_id`; `nativeUri` = `content://com.android.contacts/contacts/lookup/<lookup>` | `app/src/main/java/org/linphone/contacts/ContactLoader.kt:64, 206` |
| Локальная книга приложения | friend list `Linphone address-book`, хранится в БД linphone (`isDatabaseStorageEnabled = true`) | `refKey` = `vcard.uid` (генерируется при создании) | `ContactLoader.kt:65`; `ContactNewOrEditViewModel.kt:231-236, 264-266` |

Настройка «в какой список класть новые контакты»: `CorePreferences.friendListInWhichStoreNewlyCreatedFriends`
(ключ `app.friend_list_to_store_newly_created_contacts`, по умолчанию `Linphone address-book`) —
`app/src/main/java/org/linphone/core/CorePreferences.kt:302`.

Дополнительно: friend'ы из `Native address-book` **не** read-only (`Friend::isReadOnly()` = «read-only списка
ИЛИ флаг у друга», `liblinphone/src/friend/friend.cpp:253`; список создаётся как `Type.Default` с БД,
`ContactLoader.kt:308-322`). То есть SDK разрешает их править, но пишет только в свою БД и **ничего не знает
про ContactsProvider** — за запись в системную книгу отвечает приложение.

## 2. Что происходит сейчас (факты по коду)

**2.1 Кто открывает редактор.** `ContactViewModel.editContact()` (`ui/main/contacts/viewmodel/ContactViewModel.kt`):

- до 2026-09-11: если у контакта есть `friend.nativeUri` **и** выключен преференс `editNativeContactsInLinphone`
  (ключ `ui.edit_native_contact_in_linphone`, по умолчанию **false**) → приложение отдавало
  `Intent.ACTION_EDIT` в **системный** редактор (`ContactFragment.kt:192-203`); иначе — встроенный редактор;
- сейчас: правка **всегда** идёт во встроенный редактор (ветка `ACTION_EDIT` и сам преференс со
  switch'ем в «Настройки → Контакты» удалены — он больше ни на что не влиял).

Кнопка правки в карточке показывается при `isStored && !isReadOnly`
(`res/layout/contact_fragment.xml`), `isReadOnly` берётся из `friend.isReadOnly`
(`ContactViewModel.kt:346`) — для системных контактов она видима (значение `false`).

**2.2 Встроенный редактор.** `NewContactFragment` (создание) и `EditContactFragment` (правка) используют общий
layout `res/layout/contact_new_or_edit_fragment.xml` (+ `layout-land/`). В нём есть блок `native_save_content`
с тумблером `native_save_switch` (`@string/contact_native_save_switch_label` = «Сохранить в системные
контакты»), заголовком `contact_native_save_title` и подсказкой `contact_native_save_subtitle`. Блок **не имеет**
visibility-биндинга, то есть рисуется в обоих экранах.

Блок рисуется в обоих экранах, но до 2026-09-11 при правке он был **принудительно скрыт**: `EditContactFragment`
делал `binding.nativeSaveContent.visibility = GONE` (комментарий «Save to phone contacts is only offered when
creating a new contact») и обрабатывал только `viewModel.saveChangesEvent.observe(...)`
(`EditContactFragment.kt:140`) — то есть при правке поля не было, а системный контакт вообще уходил в
системный редактор. Подключён тумблер был только при создании: `NewContactFragment.kt:184-198` — состояние,
запрос разрешений `WRITE_CONTACTS`/`GET_ACCOUNTS` и выбор аккаунта
(`NativeContactsSaver.queryAccountChoices()`, `contacts/NativeContactsSaver.kt:73`).

**2.3 Сохранение.** `ContactNewOrEditViewModel.saveChanges()` (`ContactNewOrEditViewModel.kt:170-295`):

- всегда правит/создаёт **локального** друга: `friend.done()`; для нового контакта — генерация `refKey` из
  vCard uid и `fl.addFriend(friend)` в список из `friendListInWhichStoreNewlyCreatedFriends`
  (строки 231-266);
- затем `contactsManager.newContactAdded(friend)`, `notifyContactsListChanged()` и
  `saveChangesEvent(refKey)`.

**2.4 Запись в системную книгу.** `NativeContactsSaver.insertContact(context, account, data)`
(`NativeContactsSaver.kt:168`) — **только вставка** нового `RawContact` + строк `Data`. Методов поиска
существующего контакта и update нет. Вызывается только из `NewContactFragment.performNativeSaveAndBack()`
(`NewContactFragment.kt:332`) после проверки `WRITE_CONTACTS`.

## 3. Почему контакты раздваиваются

1. **Создание с включённым тумблером.** `saveChanges()` уже создал друга в `Linphone address-book`, а фрагмент
   дополнительно вставляет контакт в ContactsProvider (2.4). При следующей загрузке системной книги
   (`ContactLoader.parseFriends` → `addFriendsIfNeeded()` → `synchronizeFriendsWith()`,
   `ContactLoader.kt:206, 329`) тот же человек появляется вторым другом с `nativeUri` в
   `Native address-book` → **две записи** в списке контактов.
2. **Повторное добавление того же SIP/номера** (из истории звонков, вручную, из уведомления):
   `insertContact()` не ищет существующий контакт → создаётся второй `RawContact` в системной книге.
3. **Правка системного контакта идёт в системный редактор** (2.1): изменения попадают только в системную
   книгу, а локальная копия друга в БД linphone остаётся прежней до следующей синхронизации. Если же включить
   `edit_native_contact_in_linphone = true`, правки уйдут в **локальную копию** и **не** попадут в телефон.

## 4. Целевое поведение: одно место хранения на контакт

- Редактор — **только встроенный**; `Intent.ACTION_EDIT` из приложения убираем.
- В редакторе (и при создании, и при правке) — блок «Куда сохранить»: тумблер «Сохранить в системные контакты»
  + выбор аккаунта (Google/Exchange/«только телефон»); при открытии правки состояние отражает текущий источник.
- **Инвариант:** контакт хранится ровно в одном месте — либо системная книга, либо `Linphone address-book`;
  в списке контактов он показывается один раз.

Правила записи:

| Действие | Тумблер | Что делаем |
|---|---|---|
| Создание | ВКЛ | пишем **только** в ContactsProvider; локального друга не создаём (он появится как native friend после синхронизации) |
| Создание | ВЫКЛ | создаём только друга в `Linphone address-book`; ContactsProvider не трогаем |
| Правка системного (native) | ВКЛ (по умолчанию) | **update** существующего `RawContact` (найден по `nativeUri`/`refKey`) + обновляем локальную копию друга тем же значением |
| Правка системного (native) | ВЫКЛ → подтверждение | **перенос сразу**: сначала текущие значения редактора сохраняются в `Linphone address-book` (новый друг), затем удаляется системная запись и её импортированная копия из friend list; дальше это обычная правка локального контакта, а `Отмена` больше ничего не теряет |
| Правка локального | ВЫКЛ (по умолчанию) | правим друга; ContactsProvider не трогаем |
| Правка локального | ВКЛ | upsert в ContactsProvider, после успеха удаляем локального друга (перенос в системную книгу) |
| Любое сохранение | любой | перед вставкой ищем существующий контакт по SIP (`Data.SIP_ADDRESS`) и нормализованному номеру (`Phone.NORMALIZED_NUMBER`): нашли → update, иначе insert |

## 5. Решения по продукту

1. **Решение (принято 2026-09-11): перенос по подтверждению, сразу.** Если у контакта из системной книги
   пользователь выключает тумблер — после диалога подтверждения выполняется перенос **немедленно**:
   сначала текущие значения редактора сохраняются в локальную книгу приложения (`Linphone address-book`),
   и только потом удаляется системная запись (`RawContact`). Такой порядок обязателен: если удалять первым,
   то нажатие «Отмена» в редакторе оставило бы контакт стёртым везде. Дальше поведение обычное — как при
   добавлении/правке контакта приложения: `Сохранить` обновляет локального друга, `Отмена` его не трогает.
   Молча ничего не удаляем: диалог обязателен, результат пишем в лог, при неудаче — видимый тост
   (`contact_native_move_copy_failed_toast` / `contact_native_move_failed_toast`).
2. Дефолт тумблера при создании: `false` (`ContactNewOrEditViewModel.kt:80`) — оставляем (контакт по умолчанию
   живёт только в приложении, пока пользователь явно не попросит записать его в телефон).
3. Разовая «чистка» уже раздублированных контактов — **не** в этой итерации: сначала останавливаем появление
   новых дублей, миграцию существующих делаем отдельным решением.


## 6. Карта правок

| Файл | Что меняем |
|---|---|
| `ui/main/contacts/viewmodel/ContactViewModel.kt` | `editContact()`: всегда встроенный редактор, убрать ветку `ACTION_EDIT` |
| `ui/main/contacts/fragment/ContactFragment.kt` | удалить обработчик `openNativeContactEditor` (`:192-203`) |
| `ui/main/contacts/viewmodel/ContactNewOrEditViewModel.kt` | состояние «источник хранения» + его загрузка при правке; ветвление записи (система/локально); дедуп-хелперы; сохранять `refKey`/`nativeUri` при update |
| `ui/main/contacts/fragment/EditContactFragment.kt` | привязка тумблера и выбора аккаунта, запрос `WRITE_CONTACTS`, ветка `saveChangesEvent` как в `NewContactFragment` |
| `ui/main/contacts/fragment/NewContactFragment.kt` | при ВКЛ не создавать локального друга; вынести общую логику с `EditContactFragment` (базовый класс/хелпер) |
| `contacts/NativeContactsSaver.kt` | `findExistingIdBySipOrPhone()`, `updateContact(rawContactId, data)`, `insertContact()`; возвращать id созданного/обновлённого `RawContact` |
| `contacts/ContactLoader.kt`, `contacts/ContactsManager.kt` | после записи в системную книгу не создавать второго друга; синхронизация не должна «воскрешать» удалённую локальную копию |
| `core/CorePreferences.kt` | `editNativeContactsInLinphone` — удалить либо зафиксировать «редактор приложения» |
| `res/values/strings.xml`, `res/values-ru/strings.xml` | текст-статус источника («Хранится в системных контактах»), тексты предупреждений |
| `docs/README.md` | ссылка на этот файл |

## 7. Проверка на lab

Что реально лежит в системной книге — видно из adb shell (проверено на Moto g(9) play, Android 11):

```powershell
# SIP-адреса в системной книге (ищем дубли по data1)
adb -s 192.168.1.240:5555 shell 'content query --uri content://com.android.contacts/data --where "mimetype=''vnd.android.cursor.item/sip_address''"'
# raw contacts выбранного аккаунта
adb -s 192.168.1.240:5555 shell 'content query --uri content://com.android.contacts/raw_contacts --where "account_type=''com.google''"'
```

Сценарии:

| № | Шаг | Ожидаемо |
|---|---|---|
| 1 | Новый контакт, тумблер ВЫКЛ | 1 запись в списке приложения; SIP отсутствует в `content query` |
| 2 | Новый контакт, тумблер ВКЛ (Google) | 1 запись в списке приложения **и** ровно один SIP-`Data` в системной книге; локального дубля нет |
| 3 | Правка системного контакта | открылся встроенный редактор; после сохранения в системной книге новое имя, в списке — 1 запись |
| 4 | Повторное сохранение того же SIP | update, не insert: число `raw_contact`/SIP не выросло |
| 5 | Правка локального контакта, тумблер ВКЛ | контакт появился в системной книге, локальный исчез, в списке 1 запись |
| 6 | Отмена правки (back) | подтверждение отмены, в книгу ничего не пишется |
| 7 | Перезапуск приложения после 2 и 5 | дубликаты не появляются (проверка `synchronizeFriendsWith`) |

Ожидаемые строки logcat (тег `SolSIP`):

- `[Contacts Loader] Load finished, found N entries in cursor`
- `[Contacts Loader] Locally stored friends synchronized with native address book`
- `[Native Contacts Saver] Contact successfully inserted into the native address book`
- `[Contacts List Fragment] Contacts list updated with [N] items`
- для правки — `[Edit Contact Fragment] …`

Регресс вокруг контактов: список, карточка, избранное, поиск, звонок из карточки, чат с контактом, «добавить в
контакты» из истории звонков и из уведомления о пропущенном звонке (там есть предзаполнение SIP — см.
`utils/PendingAddContactSip.kt`).

## 8. Риски и откат

- **Данные.** Перенос источника и дедупликация меняют содержимое системной книги: пишем только по явному
  действию пользователя (тумблер/диалог) и всегда логируем результат; при ошибке — видимая ошибка, без
  «тихого» подгона (`docs/NO_HACKS.md`).
- **Синхронизация.** `synchronizeFriendsWith()` может вернуть «воскресший» локальный друг — специально
  проверяем сценарии 2/5/7 (перезапуск, повторная загрузка адресной книги).
- **Совместимость.** Официальный `linphone-android` так не умеет: поведение специфично для xmobile; откат —
  вернуть ветку `ACTION_EDIT` в `editContact()` (одна правка).
- **Нет доступа к системной книге** (нет разрешения/нет аккаунтов): контакт сохраняем локально и явно
  сообщаем пользователю.

## 9. Что уже реализовано (2026-09-11)

- `ContactViewModel.editContact()` — правка **всегда** открывает встроенный редактор; `openNativeContactEditor`
  и обработчик `Intent.ACTION_EDIT` (`ContactFragment`) удалены.
- `EditContactFragment` — блок «Где хранится контакт» показывается, подзаголовок зависит от текущего источника,
  тумблер подключён (разрешения, выбор аккаунта), при выключении у системного контакта — диалог подтверждения
  переноса.
- `ContactNewOrEditViewModel` — при загрузке контакта определяется источник (`nativeUri` + поиск `RawContact`
  по `refKey`/SIP/номеру на IO-потоке); `saveChangesEvent` отдаёт `SavePlan` (`target`, `localFriendRefKey`,
  `removeLocalFriend`). При выборе системной книги локальный друг **не** создаётся; при переносе в телефон
  локальный друг удаляется после успешной записи. При выключении тумблера у системного контакта выполняется
  `createLocalCopyFromCurrentValues()`: значения редактора сохраняются в книгу приложения **до** удаления
  системной записи, редактор продолжает править уже локального друга (`friend` переключается на новую запись,
  `storedInSystemBook` → `false`), а импортированная копия убирается из friend list.
- `NativeContactsSaver` — добавлены `findRawContactId()` (дедуп по контакту/SIP/номеру), `updateContact()`
  (замена управляемых полей существующего `RawContact`), `deleteContact()`, `accountForRawContact()`,
  `accountLabel()`; вставка и обновление используют общий билдер строк `Data`.
- После любой записи в системную книгу адресная книга перезагружается
  (`ContactsManager.loadContacts(activity)`), чтобы список совпадал с ней без перезапуска приложения.
- Строки EN/RU: заголовок и подзаголовки правки, диалог переноса, тосты переноса.
- Удалён мёртвый преференс `editNativeContactsInLinphone` (`CorePreferences.kt`), его LiveData и обработчик
  в `SettingsViewModel`, switch и заголовок из `res/layout/settings_contacts.xml` и строка
  `settings_contacts_edit_native_contacts_in_linphone_title` из всех локалей: настройка больше ни на что не
  влияла, а «видимый, но ничего не делающий» переключатель противоречит политике проекта.

**Осталось:** собрать APK и прогнать сценарии §7 на lab-устройстве (в первую очередь 2/3/4/5/7 — отсутствие
дублей, update вместо insert, переносы в обе стороны, поведение после перезапуска). Отдельно проверяется
удаление `RawContact` у sync-аккаунта (Google): если провайдер откажет, пользователь получит красный тост
`contact_native_move_failed_toast`, и контакт останется в обеих книгах — это ожидаемое видимое поведение,
без «тихого» обхода.


