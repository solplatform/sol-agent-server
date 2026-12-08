# Локальный (самосборный) linphone-sdk: что это и как поднять с нуля

**Статус:** артефакт собран и проверен на устройстве (см. [PINCH_TRANSLATION.md](PINCH_TRANSLATION.md),
[SDK_PATCH_ICE_CRASH.md](SDK_PATCH_ICE_CRASH.md), [SDK_PATCH_LIME_CRASH.md](SDK_PATCH_LIME_CRASH.md)).
Сам SDK в git не хранится (сотни МБ) — в git лежат **манифест набора архивов, скрипт развёртывания
дерева и патчи**, по которым он воспроизводится. Рецепт ниже прогнан целиком 2026-10-12 (см. §«Проверено»).

## Зачем он нужен

APK, собранный на официальном Maven-SDK Belledonne, **не содержит** трёх наших правок:

| Правка | Что исправляет | Маркер в дереве |
|---|---|---|
| `ice-stun-callback-null-guard.py` | SIGSEGV при создании Встречи (ICE/STUN-колбэк после смерти сессии) | `ICE-CALLBACK-GUARD` |
| `lime-callback-chatroom-guard.py` | SIGSEGV при отправке E2E-сообщения на внешний домен (LIME-колбэк после удаления комнаты) | `LIME-CALLBACK-GUARD` |
| `pinch-translate-plugin.py` + `msxmtrans/` | движок живого перевода: виртуальная звуковая карта `libmsxmtrans.so` | `XMOBILE-TRANSLATE-PLUGIN` |

Поэтому «локальный SDK» — это **официальный AAR той же версии (`5.6.0-alpha.64+2de96c4358`), в котором
заменён `liblinphone.so` (оба ABI, собранный из исходников этой же ревизии с патчами
`ICE-CALLBACK-GUARD` и `LIME-CALLBACK-GUARD`) и добавлен
`libmsxmtrans.so`** (плагин, прописанный в `org.linphone.core.BuildConfig.PLUGINS_ARRAY` — на Android
mediastreamer2 грузит плагины только по этому списку). Остальные `.so`, `classes.jar`,
`AndroidManifest.xml` и `proguard.txt` — от официального артефакта, поэтому SDK остаётся совместимым.

Сборка AAR: [`make-local-sdk-aar.ps1`](../scripts/sdk-patches/make-local-sdk-aar.ps1)
(`-NewSoDir` — где лежат `liblinphone.so`/`libmsxmtrans.so` по ABI, `-Base` — где создать `local-sdk`).

| Файл в `jni/<abi>/` | arm64-v8a | armeabi-v7a |
|---|---|---|
| `liblinphone.so` (strip) | 24 740 096 B | 17 842 972 B |
| `libmsxmtrans.so` (strip) | 13 600 B | 8 944 B |

## Как локальный SDK попадает в APK

Порядок поиска пути (реализован в [`local-sdk.ps1`](../scripts/sdk-patches/local-sdk.ps1), его
используют все скрипты сборки):

1. параметр `-LocalSdkDir`;
2. переменная окружения `XMOBILE_LOCAL_SDK`;
3. файл `scripts\sdk-patches\local-sdk.path` — **одна строка с путём**, в git его нет
   (в `.gitignore` ровно этот путь). Образец — [`local-sdk.path.example`](../scripts/sdk-patches/local-sdk.path.example).

Признак корректного пути: внутри есть
`maven_repository/org/linphone/linphone-sdk-android/maven-metadata.xml`.

Скрипт всегда печатает, с каким SDK собирается APK:

```
  SDK: локальный сборный — C:\linphone-sdk-build\local-sdk
       (патчи ICE/LIME + движок живого перевода XMobile Translate)
```

Если путь не найден, сборка **идёт**, но жёлтым предупреждается, что APK собран официальным SDK —
без патчей ICE/LIME и без движка перевода (приложение честно скажет об этом на экране «Настройка
перевода»). Тихих сборок «не того» SDK нет — см. [NO_HACKS.md](NO_HACKS.md).

Откат к официальному SDK: убрать `local-sdk.path` (или очистить `LinphoneSdkBuildDir`) и пересобрать.

## Где что лежит

| Что | Где | Размер |
|---|---|---|
| Набор архивов исходников (54 шт.) | `xrp1:~/backup-xrp1-sdk/archives` | 332 МБ |
| — из них обязательные (33 шт.: суперпроект + 31 зависимость) | там же | 252.8 МБ |
| Копия **обязательных 33** архивов | `C:\linphone-sdk-build\archives` (машина сборки) | 252.8 МБ |
| Развёрнутое дерево SDK (с патчами) | `xrp1:~/backup-xrp1-sdk/src/linphone-sdk` | ~1.2 ГБ |
| install-деревья по ABI | `xrp1:~/backup-xrp1-sdk/install-{arm64,armv7}` | 561 + 449 МБ |
| Готовые stripped `.so` | `xrp1:~/backup-xrp1-sdk/artifacts/<abi>/` | 41 МБ |
| `libmsxmtrans.so` (не stripped) | `xrp1:~/backup-xrp1-sdk/install-<abi>/lib/mediastreamer/plugins/` | 105 + 95 КБ |
| Локальный Maven-репозиторий (AAR) | `C:\linphone-sdk-build\local-sdk` | 68.8 МБ (AAR 72 103 934 B) |
| `.so` для сборки AAR | `C:\linphone-sdk-build\new-so\<abi>\` | 40.6 МБ |

В git (в этом репозитории, `scripts/sdk-patches/`):

| Файл | Что это |
|---|---|
| `sdk-archives.sha256` | sha256 всех 54 архивов набора; проверка `sha256sum -c` |
| `sdk-submodules.txt` | пинны 31 зависимости (sha + upstream-проект + путь в дереве) |
| `make-sdk-tree.sh` | развернуть дерево из архивов + наложить патчи + проверить маркеры |
| `local-sdk.path.example` | образец указателя на локальный SDK |
| `*.py`, `msxmtrans/` | сами патчи и исходник плагина (единственный источник правды) |


## Поднять на новой машине

### Вариант A: перенести готовое (быстро, без сборки SDK)

Сборка SDK — самый долгий и хрупкий шаг (NDK, cmake-пресеты, ~7.5 ГБ места). Если есть доступ к
существующим машинам, копируем результат:

```powershell
# 1) готовые .so с инфра-сервера (уникальны только они: дерево и build-каталоги не нужны).
#    liblinphone.so в artifacts/<abi>/ уже stripped; плагин берётся из install-<abi> и стрипуется здесь же.
scp xrp1:~/backup-xrp1-sdk/artifacts/arm64-v8a/liblinphone.so    C:\linphone-sdk-build\new-so\arm64-v8a\
scp xrp1:~/backup-xrp1-sdk/artifacts/armeabi-v7a/liblinphone.so  C:\linphone-sdk-build\new-so\armeabi-v7a\
scp xrp1:~/backup-xrp1-sdk/install-arm64/lib/mediastreamer/plugins/libmsxmtrans.so C:\linphone-sdk-build\new-so\arm64-v8a\
scp xrp1:~/backup-xrp1-sdk/install-armv7/lib/mediastreamer/plugins/libmsxmtrans.so C:\linphone-sdk-build\new-so\armeabi-v7a\
# llvm-strip входит в Android NDK (в Windows — .exe; подставьте свою версию NDK)
$strip = "$env:LOCALAPPDATA\Android\Sdk\ndk\27.0.12077973\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-strip.exe"
& $strip --strip-unneeded C:\linphone-sdk-build\new-so\arm64-v8a\libmsxmtrans.so
& $strip --strip-unneeded C:\linphone-sdk-build\new-so\armeabi-v7a\libmsxmtrans.so

# 2) собрать локальный Maven-репозиторий из официального AAR (нужен JDK: javap/javac)
.\scripts\sdk-patches\make-local-sdk-aar.ps1 -NewSoDir C:\linphone-sdk-build\new-so -Base C:\linphone-sdk-build

# 3) указать путь и проверить, что сборка его видит
Copy-Item scripts\sdk-patches\local-sdk.path.example scripts\sdk-patches\local-sdk.path
# в local-sdk.path оставить одну строку: C:\linphone-sdk-build\local-sdk
.\build-install-debug.cmd      # в логе должно быть «SDK: локальный сборный»
```

Если на прежней машине уже есть каталоги `C:\linphone-sdk-build\local-sdk` и `...\new-so` — достаточно
скопировать их целиком (68.8 + 40.6 МБ), пересобирать AAR не нужно. Официальный AAR той же версии
скрипт берёт из Gradle-кеша, поэтому нужна хотя бы одна успешная синхронизация Gradle на новой машине.

### Вариант B: собрать SDK самому

Инструменты: **Linux** (xrp1 или WSL) — на Windows сборка SDK не проверялась. Нужны `cmake`, `ninja`,
`meson`, `swig`, `perl`, `make`, `gcc/g++`, `python3`, JDK (для JNI-обвязки `getCore` и `pystache`),
**NDK r27c** (`tools/android-ndk-r27c` на xrp1; качается с dl.google.com). Место на диске: ≈7.5 ГБ.

**Шаг 1. Взять только обязательные архивы.** 33 файла (252.8 МБ) — это `_superproject.tar.gz` + 31
зависимость (`external/*`, `bcg729`, `bcmatroska2`, `msoboe/oboe`, `belle-sip/tester/cpp-httplib`).
Остальные 21 архив в наборе xrp1 — копии модулей Belledonne, они уже целиком лежат в
`_superproject.tar.gz`, поэтому копировать их не нужно.

```bash
mkdir -p ~/sdk-src && cd ~/sdk-src
scp -r xrp1:~/backup-xrp1-sdk/archives .        # 332 МБ; можно взять только 33 обязательных
```

Если xrp1 недоступен, но есть машина сборки — обязательные 33 архива лежат в
`C:\linphone-sdk-build\archives` (хеши сверены с манифестом: 33/33). Переносим их любым способом.

**Шаг 2. Дерево + патчи** (скрипт из этого репозитория, идемпотентен):

```bash
scripts/sdk-patches/make-sdk-tree.sh \
    --archives ~/sdk-src/archives \
    --dest     ~/sdk-src/linphone-sdk \
    --essential-only --verify
```

Скрипт сверяет sha256 (`--verify`), раскладывает `linphone-sdk-<sha>` из суперпроекта, распаковывает
зависимости (`external__opus.tar.gz` → `external/opus`, `--strip-components=1`), накладывает три патча
и печатает таблицу маркеров. `--dry-run` показывает план, ничего не меняя (удобно проверить копию
набора на новой машине). Повторный запуск по тому же каталогу перезаписывает исходники из архивов и
накладывает патчи заново — результат тот же; сами патч-скрипты на уже пропатченном дереве отвечают
«already patched».

**Шаг 3. Сборка обоих ABI** (пресеты SDK: `android-arm64` / `android-armv7`):

```bash
export ANDROID_NDK_HOME=~/sdk-src/tools/android-ndk-r27c
cd ~/sdk-src/linphone-sdk
cmake --preset=android-arm64 -B ../build-arm64 -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DCMAKE_INSTALL_PREFIX=../install-arm64 -DLINPHONESDK_VERSION='5.6.0-alpha.64+2de96c4358'
cmake --build ../build-arm64 --target install -j 3
cmake --preset=android-armv7 -B ../build-armv7 -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DCMAKE_INSTALL_PREFIX=../install-armv7 -DLINPHONESDK_VERSION='5.6.0-alpha.64+2de96c4358'
cmake --build ../build-armv7 --target install -j 3
```

`install-<abi>/lib/mediastreamer/plugins/libmsxmtrans.so` — доказательство, что плагин собрался.

**Шаг 4. strip и раскладка `.so`.** В дереве лежат unstripped библиотеки (arm64: `liblinphone.so`
206.5 МБ → 24.7 МБ после strip, плагин 107.4 КБ → 13.6 КБ):

```bash
NDK=~/sdk-src/tools/android-ndk-r27c/toolchains/llvm/prebuilt/linux-x86_64/bin
for abi in arm64 armv7; do
    $NDK/llvm-strip --strip-unneeded install-$abi/lib/liblinphone.so
    $NDK/llvm-strip --strip-unneeded install-$abi/lib/mediastreamer/plugins/libmsxmtrans.so
done
mkdir -p artifacts/arm64-v8a artifacts/armeabi-v7a
cp install-arm64/lib/liblinphone.so                        artifacts/arm64-v8a/
cp install-armv7/lib/liblinphone.so                        artifacts/armeabi-v7a/
cp install-arm64/lib/mediastreamer/plugins/libmsxmtrans.so artifacts/arm64-v8a/
cp install-armv7/lib/mediastreamer/plugins/libmsxmtrans.so artifacts/armeabi-v7a/
```

После этого `artifacts/<abi>/` — единая точка переноса: оба `.so` для `make-local-sdk-aar.ps1`.

**Шаг 5. AAR и указатель** — команды из §«Вариант A», шаги 2-3.

### Проверка, что SDK «тот самый»

- маркеры в дереве (таблицу печатает скрипт): `ICE-CALLBACK-GUARD` 1+3, `LIME-CALLBACK-GUARD` 4,
  `XMOBILE-TRANSLATE-PLUGIN` 1, `msxmtrans` 5;
- в бинарниках: `strings -a liblinphone.so | grep -c ICE-CALLBACK-GUARD` (и `LIME-CALLBACK-GUARD`),
  `strings -a libmsxmtrans.so | grep XMTrans`;
- размеры `.so` и `PLUGINS_ARRAY` — таблицы выше и [PINCH_TRANSLATION.md](PINCH_TRANSLATION.md) §«Проверка»;
- на устройстве: `Plugin loaded`, `[XMTrans] virtual sound card [...] registered`, экран «Настройка
  перевода» не пишет про отсутствие движка;
- в логе сборки APK: `SDK: локальный сборный — ...`.

## Если xrp1 недоступен (или потерян)

| Что нужно | Копия вне xrp1 | Что делать |
|---|---|---|
| Приложение, патчи, манифест, скрипт | **в git** (приватный GitHub) | `git clone` — этого достаточно, чтобы начать |
| Обязательные 33 архива (252.8 МБ) | `C:\linphone-sdk-build\archives` на машине сборки (сверено 33/33) | скопировать/заархивировать в надёжное место |
| Готовый `local-sdk` (AAR, 68.8 МБ) + `new-so` (40.6 МБ) | `C:\linphone-sdk-build\` на машине сборки | скопировать целиком, сборку SDK не повторять |
| Дерево SDK, build/install-каталоги, NDK | только xrp1 | либо собрать заново из архивов (§«Вариант B»), либо потерять |

**Почему архивы нельзя просто скачать заново:** `gitlab.linphone.org` недоступен из датацентров
(xrp1, немецкий сервер) и заблокирован в РФ, а GitHub-зеркала Belledonne «заморожены» — пиннутых
коммитов там нет. Единственный проверенный источник дерева нужной ревизии — этот набор архивов
(подробности — [SDK_PATCH_ICE_CRASH.md](SDK_PATCH_ICE_CRASH.md) §«Артефакт: как собран»).

**Чего не будет без архива:** патчей ICE/LIME и движка живого перевода. APK всё равно соберётся — на
официальном Maven-SDK; это не «тихая» подмена: скрипт сборки предупреждает в логе, а приложение
показывает на экране настроек перевода, что движка в этой сборке нет.

**Рекомендация (продуктовое решение владельца, пока не сделано):** положить обязательные архивы
и/или готовый `local-sdk` в место, независимое и от xrp1, и от gitlab — приватный GitHub Release
(asset в репозитории xmobile) или внешний носитель. Тогда подъём на новой машине сводится к скачиванию
70-250 МБ. Долг зафиксирован в [DEBTS.md](DEBTS.md).

## Почему SDK не в git

| Что | Размер | В git? |
|---|---|---|
| Набор архивов | 332 МБ (обязательные 252.8 МБ) | нет — только их sha256-манифест |
| Развёрнутое дерево | ~1.2 ГБ | нет — есть скрипт развёртывания |
| `build-arm64` + `build-armv7` | 2.9 ГБ | нет |
| `install-arm64` + `install-armv7` | 1 ГБ | нет |
| NDK r27c | 2.0 ГБ | нет (качается с dl.google.com) |
| Локальный SDK (AAR) | 68.8 МБ | нет — собирается `make-local-sdk-aar.ps1` |

Вместо бинарей в git лежит воспроизводимость: манифест хешей (`sdk-archives.sha256`), пинны
зависимостей (`sdk-submodules.txt`), скрипт развёртывания (`make-sdk-tree.sh`) и сами патчи. По ним
дерево и артефакт восстанавливаются детерминированно — это и проверено ниже.

## Проверено (2026-10-12, xrp1 + машина сборки)

- `bash -n make-sdk-tree.sh` — синтаксис ok; `--dry-run` на реальном наборе: 53 архива, 21 пропуск
  (ровно копии модулей Belledonne).
- Полный прогон `make-sdk-tree.sh --essential-only --verify`: дерево 779 МБ; `sha256sum -c` —
  **54/54 OK**; патчи применились к `liblinphone/src/nat/nat-policy.cpp`,
  `liblinphone/src/nat/ice-service.cpp`,
  `liblinphone/src/chat/encryption/lime-x3dh-encryption-engine.cpp`, `cmake/BCProjects.cmake` и
  `msxmtrans/`; маркеры в дереве — 1 / 3 / 4 / 1 / 5.
- Идемпотентность: повторный запуск патчей по пропатченному дереву — «already patched»,
  `nothing to patch (BCProjects.cmake already wired)`.
- Байтовое совпадение (SAME) шести файлов с деревом, из которого собран рабочий SDK: два ICE-файла,
  LIME-файл, `BCProjects.cmake`, `msxmtrans.cpp`, `msxmtrans/CMakeLists.txt`.
- Копия обязательных 33 архивов на машине сборки сверена с манифестом: **33/33 совпали**.
- Временные каталоги прогона на xrp1 удалены (0 файлов).
- Этим прогоном **не** перепроверялись: сам `cmake`-билд (он собран ранее из этого же набора — см.
  строку **Статус** выше и [SDK_PATCH_ICE_CRASH.md](SDK_PATCH_ICE_CRASH.md)) и сборка на Windows/WSL.
