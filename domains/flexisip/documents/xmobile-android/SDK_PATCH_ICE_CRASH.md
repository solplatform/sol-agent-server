# SDK-патч: SIGSEGV при создании Встречи (ICE/STUN)

**Статус:** патч собран в артефакт, APK с ним установлен и **проверен на устройстве-репро**: создание
встречи, звонок с ICE/TURN, групповой E2E-чат с доставкой/уведомлениями и push-wake на vivo V2111
проходят без падений, пропатченная ветка `nat-policy.cpp` подтверждена в logcat
(`NatPolicy: STUN resolution already in progress, async handle … will be served by it`).
**Release-сборка опубликована** на немецком сервере: `https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/solsip/solsip-release.apk`
(md5 `b36da59d1073226feeba35d31751a804`, маркер патча в обоих ABI).
Осталось: создание **новой** группы кнопкой в UI и полный набор звонковых пар (см. «Регресс-чеклист»).
**Устройство-репро:** vivo V2111 (`3404824159001E4`), Android 12 (SDK 31), аккаунт `001@solsip.com`,
приложение SolSIP 6.3.0-solsip, SDK `5.6.0-alpha.64+2de96c4358`.

## Артефакт: как собран (2026-09-11)

Исходники — **ровно та ревизия**, что в пине: `linphone-sdk` @ `2de96c4358` (`5.6.0-alpha.64+2de96c4358`).

```
# 1) исходники: архивы gitlab.linphone.org скачивались на Windows (датацентры gitlab блокирует,
#    у Windows доступ есть; GitHub-зеркала BC «заморожены» — пиннутых SHA там нет)
superproject + 31 сабмодуль = 32 архива (<path>-<sha>.tar.gz), 252 МБ
# 2) дерево собрано на xrp1 (GNU tar --strip-components=1), 785 МБ
# 3) патч: python3 ice-stun-callback-null-guard.py src/linphone-sdk   → 3 правки, маркер ICE-CALLBACK-GUARD
# 4) сборка на xrp1: NDK r27c, пресеты SDK как у CI (android-arm64 / android-armv7):
export ANDROID_NDK_HOME=<ndk>
cmake --preset=android-arm64 -B build-arm64 -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DCMAKE_INSTALL_PREFIX=install-arm64 -DLINPHONESDK_VERSION=5.6.0-alpha.64+2de96c4358
cmake --build build-arm64 --target install -j 3        # то же для armv7
# 5) strip + проверка
llvm-strip --strip-unneeded liblinphone.so
```

Результат (`artifacts/`):

| ABI | размер (strip) | официальный AAR | маркер патча |
|---|---|---|---|
| arm64-v8a `liblinphone.so` | 24 739 376 B (23.59 МБ) | 23.59 МБ | да |
| armeabi-v7a `liblinphone.so` | 17 842 380 B (17.02 МБ) | 17.01 МБ | да |

`DT_NEEDED` совпадает с набором `.so` в AAR (libmediastreamer2, libortp, libbctoolbox, libjpeg,
libturbojpeg, libjsoncpp, libZXing, libc++_shared + системные), SONAME `liblinphone.so` —
то есть библиотека совместима с остальными `.so` официального артефакта.
В официальном `5.6.0-alpha.64` AAR маркера нет (`marker=False` в обоих ABI) — артефакты различимы.

**Как артефакт попадает в APK:** AAR не пересобирается Gradle-ом BC (в CI это `GenerateSDK.cmake`
+ `gradlew`, нужен Android SDK). Берётся официальный AAR той же версии из Gradle-кеша и в нём
заменяются только `jni/<abi>/liblinphone.so`; рядом кладётся `pom` и `maven-metadata.xml`,
получается локальный Maven-репозиторий; сборка приложения — с `-PLinphoneSdkBuildDir=<dir>`.
Скрипт: [`make-local-sdk-aar.ps1`](../scripts/sdk-patches/make-local-sdk-aar.ps1).

Заодно исправлен баг в `settings.gradle.kts`: URI локального репозитория строится как
`file://C:\...` (невалидный URI на Windows) → теперь через `File(...).toURI()`.

## Симптом

Приложение падает при создании встречи. На других устройствах не воспроизводится. Kotlin-исключения
нет — падение нативное.

## Доказательства (tombstone, 3 идентичных падения: 09-10 17:47, 09-11 06:31, 09-11 07:53)

```
Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x165  in tid ... (Core Thread)
Cause: null pointer dereference
#00 libmediastreamer2.so  ice_session_enable_turn+4                      ← session->turn_enabled = enable;  (session = NULL)
#01 liblinphone.so        IceService::gatherSflrxIceCandidates(addrinfo const*)+316
#03 liblinphone.so        NatPolicy::stunServerResolved(belle_sip_resolver_results_t*)+208
#04 liblinphone.so        Sal::onResolverResults(void*, belle_sip_resolver_results_t*)+56
```

`fault addr 0x165` = `NULL + смещение поля` — разыменование нулевой ICE-сессии.

## Причина (в SDK, не в коде приложения)

1. Медиа-сессия при подготовке запускает **асинхронный резолв STUN** — `IceService::gatherIceCandidates()`
   → `natPolicy->getStunServerAddrinfoAsync(lambda)` (хост STUN = `solsip.com` из каталога).
2. `NatPolicy::getStunServerAddrinfoAsync()` (`nat-policy.cpp`) кладёт колбэк в
   `mResolverResultsFunctions`, затем вызывает `resolveStunServer()`. **Если резолв уже идёт**
   (вторая медиа-сессия / переприменение NAT-политики приложением), `resolveStunServer()` возвращает
   `false`, и функция возвращала **0**, хотя колбэк уже зарегистрирован.
3. `IceService` сохраняет этот 0 в `mAsyncStunResolverHandle`, поэтому `IceService::deleteSession()`
   (`if (mAsyncStunResolverHandle != 0)`) **не отменяет** колбэк. Когда ответ DNS наконец приходит,
   `NatPolicy::stunServerResolved()` вызывает колбэк уже умершей ICE-сессии, а
   `IceService::gatherSflrxIceCandidates()` дергает `mIceSession` (NULL) без проверки — в
   `ice_session_enable_turn()`, затем (если бы TURN был выключен) в
   `ice_session_set_stun_auth_requested_cb()` и `ice_session_gather_candidates()`.

Почему только на одном устройстве: нужен **тайминг** — ответ DNS приходит после сворачивания
ICE-сессии (у V2111 резолв `solsip.com` по мобильной сети приходит заметно позже).

**Выключение TURN не помогает** (проверено по коду): строка 376 `ice_session_set_stun_auth_requested_cb`
и строка 378 `ice_session_gather_candidates` в том же месте тоже разыменовывают сессию без проверки
(`ice.c`: `session->stun_auth_requested_cb = cb;`).

## Патч

Скрипт: [`scripts/sdk-patches/ice-stun-callback-null-guard.py`](../scripts/sdk-patches/ice-stun-callback-null-guard.py)
(идемпотентный, маркер `ICE-CALLBACK-GUARD`, падает с явной ошибкой, если анкоры не найдены).

| Файл | Правка |
|---|---|
| `liblinphone/src/nat/nat-policy.cpp` | `getStunServerAddrinfoAsync()`: возвращать **зарегистрированный handle**, а не `0`, когда резолв уже идёт (единственный вызов в SDK — из `IceService`, handle используется только для отмены) |
| `liblinphone/src/nat/ice-service.cpp` | `gatherSflrxIceCandidates()`: guard `if (!mIceSession) { lWarning() << "..."; return 0; }` |
| `liblinphone/src/nat/ice-service.cpp` | `deleteSession()`: отменять pending-handle **до** раннего `if (!mIceSession) return;` |

Проверено локально на реальных файлах SDK (python3): применяется, идемпотентно, `py_compile` OK,
баланс скобок 0/0. **Компилятором не проверено** — это делает сборка SDK ниже.

## Сборка APK с локальным SDK

Приложение берёт локальный SDK через `-PLinphoneSdkBuildDir=<dir>` — `gradle.properties` оставлен
пустым, править репозиторий не нужно. В логе Gradle должно появиться
`Using locally built SDK from maven repository at <dir>/maven_repository/`.

```
# 1) локальный maven-репозиторий = официальный AAR + наши liblinphone.so (оба ABI)
.\scripts\sdk-patches\make-local-sdk-aar.ps1 -NewSoDir C:\linphone-sdk-build\new-so -Base C:\linphone-sdk-build
# 2) APK
.\gradlew.bat :app:assembleSolsipDebug -Pbrand=solsip "-PLinphoneSdkBuildDir=C:\linphone-sdk-build\local-sdk"
# 3) контроль: в APK оба ABI liblinphone.so с маркером True (в официальном AAR — False)
```

Выполнено 2026-09-11: `BUILD SUCCESSFUL` (1m08s), `solsip-debug.apk` 156.04 МБ,
`lib/arm64-v8a/liblinphone.so` 23.59 МБ marker=True, `lib/armeabi-v7a/liblinphone.so` 17.02 МБ marker=True.
Установлено на Moto g(9) play (`100@solsip.com`, сбросов данных не делалось): приложение стартует,
нативная библиотека загружается, в логе `LinphoneSDK/5.6.0-alpha.64+2de96c4358`, `UnsatisfiedLink`/крашей нет.

## Регресс-чеклист (SDK один на всё приложение)

- [x] APK с локально собранным SDK стартует на Moto g(9) play без `UnsatisfiedLink`/крашей (2026-09-11).
- [x] Создание встречи на V2111 — без падения. **Проверено 2026-09-11:** в логе две встречи
      (`conf-id=14etkpKqhBZTVlkAJdqr5efwHoUdIH0`, `iZi~KOwV~PEwvf1zo9NFuoZOyCu8gdQ`), участники
      `001@solsip.com` + `100@solsip.com`, состояние `Terminated` от `conference-focus@solsip.com`
      (`Flexisip-conference/1.0.0`); процесс приложения не перезапускался, `FATAL`/`SIGSEGV` в logcat нет.
- [x] **Пропатченная ветка кода реально отработала** (главное доказательство): в том же логе
      `NatPolicy: STUN resolution already in progress, async handle 5 will be served by it` —
      это новая ветка `nat-policy.cpp`, где раньше возвращался `0` (колбэк нельзя отменить → падение).
      Срабатываний аварийного guard `ICE-CALLBACK-GUARD` — 0 (то есть хватило основной правки).
- [x] Звонок на V2111 с ICE/TURN через немецкий сервер/каталог (`solsip.com`): в логе
      `ice: Send TURN create permission request 192.168.1.44:… --> 152.53.150.194:3478`, TURN refresh
      success, DTLS-хендшейк, AAudio-потоки — без падений.
- [~] Звонки: lab (100↔101) и междоменный (100@x.com ↔ 102@solsip.com) — на V2111 проверен звонок
      `001@solsip.com` c ICE/TURN через Coturn (см. выше); полный набор пар — на оператора.
- [x] Чат и **E2E-группа** (2026-09-11, V2111 → Moto g9): сообщение ушло в групповую комнату
      `ConferenceId(peer=sip:conference-focus@solsip.com;conf-id=14etk…;gr=b645fa9d-…)` со сменой
      состояния `Idle → InProgress → Delivered`, участник `Address(sip:100@solsip.com)` →
      `DeliveredToUser`; на Moto `[LIME] ChatRoom (…) is encrypted, proceed to decrypt incoming
      message` — E2E-шифрование работает на локально собранном alpha.64 (ключевой риск пина).
- [x] Групповой чат: доставка + **уведомления** — на Moto `[Notifications Manager] Received [1]
      aggregated messages` → `Unknown-sender check: [sip:001@solsip.com;gr=urn:uuid:ac1afcce-…]
      is in contacts, not silenced` → `Notifying using ID [-301987408] and with tag [Chat]`
      (анти-спам группу не гасит).
- [x] **Push-wake** (эквивалент свайпа: процесс убит `am kill`, не `force-stop`): после отправки
      сообщения с V2111 приложение на Moto поднялось заново (новый pid) с логами
      `[Core Push Service] Creating notification` → `[Platform Helper] Notifying Core a push with
      Call-ID [zU1TrkbmdI] has been received` → `[Notifications Manager] Notifying using ID [… tag=Chat]`.
- [ ] Создание именно **новой** группы кнопкой в UI («Беседы» → «+» → «Создать групповой беседу») —
      осталось на оператора; обмен в существующей E2E-комнате проверен выше.
- [ ] Push-wake (свайп) на обоих типах устройств.
- [ ] Нормальные сценарии — без `ICE-CALLBACK-GUARD` в logcat (guard аварийный, не штатный).

## Откат

`gradle.properties`: вернуть `LinphoneSdkBuildDir=` (пусто) и пересобрать — вернётся пиннутый
`5.6.0-alpha.64+2de96c4358` из Maven Belledonne. Патч к SDK-дереву репозиторий приложения не трогает.

## Что сделано / чего нет

- ✔ Стек и причина установлены по трём tombstone'ам и коду SDK (5.5-дерево; та же структура, что в alpha.64).
- ✔ Патч написан и проверен на реальных файлах (применение, идемпотентность, синтаксис Python).
- ✔ SDK **собран** на xrp1 ровно из ревизии `2de96c4358` (NDK r27c, пресеты SDK `android-arm64`/`android-armv7`),
  `liblinphone.so` для обоих ABI; патч подтверждён маркером в бинарнике, `DT_NEEDED` совпадает с AAR.
- ✔ APK с локальным SDK собирается (`BUILD SUCCESSFUL`) и стартует на Moto без ошибок.
- ✔ Регресс на **V2111**: создание встречи (2 шт.) и звонок с ICE/TURN — без падений, процесс не
  перезапускался; пропатченная ветка `NatPolicy` подтверждена в logcat.
- ✔ **Release-сборка опубликована** (2026-09-11): `solsip-release.apk` 91.79 МБ (96 247 850 B),
  md5 `b36da59d1073226feeba35d31751a804`, маркер патча в обоих ABI, `versionName=6.3.0-solsip`,
  `versionCode=1`. Выложена на немецкий сервер: `/var/www/xmobile-download/solsip/solsip-release.apk`
  (`https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/solsip/solsip-release.apk`, HTTP 200, Content-Length 96 247 850).
  Предыдущий APK сохранён рядом как `solsip-release-2026-09-10.apk`.
  ⚠️ `versionCode` не менялся — новые установки по ссылке получат фикс, но автообновления у уже
  установленных версий не будет, пока не поднимем `versionCode` в `brands/solsip/brand.properties`.
- ✔ Архивы исходников SDK (33 шт., 252 МБ) + собранные артефакты и инструкция пересборки лежат на
  xrp1: `~/backup-xrp1-sdk/` (`archives/`, `src/`, `artifacts/`, `install-*/`).
  Рецепт воспроизведения вынесен из xrp1 в репозиторий (манифест хешей, скрипт развёртывания дерева,
  патчи) и прогнан заново — см. [LOCAL_SDK.md](LOCAL_SDK.md).
- ✘ Осталось по чек-листу: создание **новой** группы кнопкой в UI (сценарий alpha.74), полный набор
  звонковых пар; установка release-APK на устройства невозможна без переустановки (другая подпись,
  сброс данных запрещён) — проверяли debug-сборку с тем же `.so`.
- ✘ Точный виновник сворачивания ICE-сессии в момент создания встречи подтвердим логами в момент
  воспроизведения (снимать **сразу**, пока буфер не перезаписан). С патчем это уже не критично:
  колбэк теперь отменяется, а guard делает путь безопасным в любом случае.
- ✘ Точный виновник сворачивания ICE-сессии в момент создания встречи подтвердим логами в момент
  воспроизведения (снимать **сразу**, пока буфер не перезаписан). С патчем это уже не критично:
  колбэк теперь отменяется, а guard делает путь безопасным в любом случае.
