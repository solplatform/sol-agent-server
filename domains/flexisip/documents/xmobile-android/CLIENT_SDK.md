# XMobile — linphone-sdk: пин, локальная сборка, патчи

> Нативный SDK не «плавает». Критичные фиксы — в локальном AAR с патченным `liblinphone.so` (+ плагин перевода при необходимости).

---

## 1. Правило версии

В `gradle/libs.versions.toml` — **точная** версия артефакта, не `"5.6.+"`.

**Known-good (продуктовый пин):** `5.6.0-alpha.64+2de96c4358`

| Версия | Результат |
|--------|-----------|
| alpha.64 (пин) | новые same-domain E2E-комнаты создаются и шлют сообщения |
| alpha.74 (регресс) | новая E2E-комната: сообщения навсегда Queued («subscription still underway»); возможен нативный краш LIME |

При любом апгрейде SDK обязательно: создание **новой** E2E-комнаты в обе стороны на стенде (не только отправка в старой комнате и не только Basic IM).

Диагностика «часы/Queued»: user-agent / logcat `LinphoneSDK/5.6.0-alpha.…` сверить с пином; A/B со старой сборкой до правок сервера.

---

## 2. Зачем локальный SDK

Официальный Maven-AAR **не** содержит наших правок:

| Патч | Проблема |
|------|----------|
| ICE-CALLBACK-GUARD | SIGSEGV при создании «Встречи» (STUN-колбэк после смерти ICE-сессии) |
| LIME-CALLBACK-GUARD | SIGSEGV при E2E на внешний домен без key bundle (колбэк после Deleted room) |
| XMOBILE-TRANSLATE-PLUGIN (`libmsxmtrans.so`) | движок живого перевода (виртуальная sound card) |

Локальный артефакт = официальный AAR **той же** версии, где заменён `liblinphone.so` (arm64 + armv7) и при необходимости добавлен `libmsxmtrans.so` в jni + `PLUGINS_ARRAY`.

---

## 3. Как APK берёт локальный SDK

Порядок (скрипты сборки):

1. параметр `-LocalSdkDir` / `-PLinphoneSdkBuildDir`
2. env `XMOBILE_LOCAL_SDK`
3. файл `scripts/sdk-patches/local-sdk.path` (одна строка пути; в git только `.example`)

Признак пути: внутри есть `maven_repository/org/linphone/linphone-sdk-android/maven-metadata.xml`.

В логе сборки явно: «SDK: локальный сборный» или предупреждение, что идёт официальный Maven (без патчей/перевода). Тихой подмены нет.

Откат: убрать path / очистить `LinphoneSdkBuildDir` → пересобрать.

---

## 4. Патч ICE (SIGSEGV Встреча)

**Симптом:** native crash при создании встречи; `ice_session_enable_turn` на NULL session.  
**Условие:** async STUN resolve ещё идёт, ICE-сессия уже уничтожена; `getStunServerAddrinfoAsync` возвращал `0`, колбэк нельзя отменить.

**Суть правок** (`nat-policy.cpp`, `ice-service.cpp`):

- возвращать зарегистрированный handle, если resolve уже in progress;
- guard `if (!mIceSession)` в gather;
- в `deleteSession` отменять pending handle до раннего return.

Маркер в `.so`: `ICE-CALLBACK-GUARD`.  
Выключение TURN **не** лечит (другие deref на той же сессии).

---

## 5. Патч LIME (SIGSEGV исходящее E2E)

**Симптом:** отправка E2E на адрес без пригодного X3DH bundle; комната успевает стать `Deleted`; колбэк делает `message->getChatRoom()->…` без проверки → NULL deref.

**Суть правок** (`lime-x3dh-encryption-engine.cpp`):

- в начале колбэка один раз взять chat room; при nullptr — warning и выход с Error;
- ветка ошибки: `setParticipantState` только при живой conference с адресом me.

Маркер: `LIME-CALLBACK-GUARD`.  
Ожидаемо: сообщение `NotDelivered`, процесс жив.

---

## 6. Воспроизведение локального SDK (схема)

В git приложения (не бинарники SDK):

- манифест хешей архивов исходников нужной ревизии;
- список submodule pin;
- скрипт развёртывания дерева + наложения патчей;
- скрипт сборки local Maven-репо из официального AAR + новых `.so`.

**Не** хранить в git полные дерево/NDK/AAR (сотни МБ–ГБ).

Краткий pipeline:

1. Архивы исходников **ровно** ревизии пина (upstream GitLab часто недоступен из ДЦ — набор архивов = единственный проверенный источник).  
2. Развернуть дерево → наложить патчи → проверить маркеры.  
3. CMake presets `android-arm64` / `android-armv7`, NDK (проверено r27c), install, strip.  
4. Подменить `jni/<abi>/liblinphone.so` (+ plugin) в копии официального AAR → local maven repo.  
5. Собрать APK с `-PLinphoneSdkBuildDir=…`.  
6. Проверить маркеры в `.so` внутри APK (`strings` / скрипт).

Место на диске полной пересборки SDK — порядка нескольких ГБ. Часто достаточно перенести уже собранные stripped `.so` + пересобрать только AAR-обёртку.

---

## 7. Регресс-чеклист после смены SDK/патча

- [ ] Старт APK без `UnsatisfiedLink` / SIGSEGV  
- [ ] Создание **новой** same-domain E2E-комнаты, сообщения в обе стороны Delivered  
- [ ] Создание встречи (A/V conference UI) без падения; при ICE — без ICE-CALLBACK-GUARD в штатном пути  
- [ ] Звонок с ICE/TURN  
- [ ] Групповой E2E + уведомление + push-wake после swipe  
- [ ] E2E на внешний домен без bundle → NotDelivered, без краша  
- [ ] Экран перевода: движок виден, если `libmsxmtrans` в сборке  

User-agent/log: `LinphoneSDK/5.6.0-alpha.64+2de96c4358` (или актуальный пин).

---

## 8. Связь с сервером

Патчи **не** заменяют серверные требования: GRUU, RegEvent, LIME URL из каталога, `fork-late`, conference factory.  
Регресс «новая комната Queued» сначала сверять **версию SDK в APK**, потом сервер.
