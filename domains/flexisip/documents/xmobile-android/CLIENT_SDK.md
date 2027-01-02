# XMobile — linphone-sdk: pin, local build, patches

> Native SDK does not "float". Critical fixes — in local AAR with patched `liblinphone.so` (+ translation plugin if needed).

---

## 1. Version rule

In `gradle/libs.versions.toml` — **exact** artifact version, not `"5.6.+"`.

**Known-good (product pin):** `5.6.0-alpha.64+2de96c4358`

| Version | Result |
|--------|--------|
| alpha.64 (pin) | new same-domain E2E rooms created and send messages |
| alpha.74 (regression) | new E2E room: messages forever Queued ("subscription still underway"); possible native LIME crash |

On any SDK upgrade, mandatory: create a **new** E2E room in both directions on the stand (not only sending in old room and not only Basic IM).

"Spinning/Queued" diagnostics: user-agent / logcat `LinphoneSDK/5.6.0-alpha.…` compare with pin; A/B with old build before server changes.

---

## 2. Why local SDK

Official Maven-AAR **does not** contain our fixes:

| Patch | Problem |
|------|---------|
| ICE-CALLBACK-GUARD | SIGSEGV on "Meeting" creation (STUN callback after ICE session death) |
| LIME-CALLBACK-GUARD | SIGSEGV on E2E to external domain without key bundle (callback after Deleted room) |
| XMOBILE-TRANSLATE-PLUGIN (`libmsxmtrans.so`) | live translation engine (virtual sound card) |

Local artifact = official AAR of the **same** version, where `liblinphone.so` (arm64 + armv7) is replaced and if needed `libmsxmtrans.so` added to jni + `PLUGINS_ARRAY`.

---

## 3. How APK takes local SDK

Order (build scripts):

1. parameter `-LocalSdkDir` / `-PLinphoneSdkBuildDir`
2. env `XMOBILE_LOCAL_SDK`
3. file `scripts/sdk-patches/local-sdk.path` (one line of path; in git only `.example`)

Path indicator: inside there is `maven_repository/org/linphone/linphone-sdk-android/maven-metadata.xml`.

Build log explicitly: "SDK: local build" or warning that official Maven is used (without patches/translation). No silent substitution.

Rollback: remove path / clear `LinphoneSdkBuildDir` → rebuild.

---

## 4. ICE patch (SIGSEGV Meeting)

**Symptom:** native crash on meeting creation; `ice_session_enable_turn` on NULL session.  
**Condition:** async STUN resolve still running, ICE session already destroyed; `getStunServerAddrinfoAsync` returned `0`, callback cannot be cancelled.

**Essence of fixes** (`nat-policy.cpp`, `ice-service.cpp`):

- return registered handle if resolve already in progress;
- guard `if (!mIceSession)` in gather;
- in `deleteSession` cancel pending handle before early return.

Marker in `.so`: `ICE-CALLBACK-GUARD`.  
Turning off TURN **does not** fix (other deref on same session).

---

## 5. LIME patch (SIGSEGV outgoing E2E)

**Symptom:** sending E2E to address without valid X3DH bundle; room manages to become `Deleted`; callback does `message->getChatRoom()->…` without check → NULL deref.

**Essence of fixes** (`lime-x3dh-encryption-engine.cpp`):

- at start of callback once take chat room; at nullptr — warning and exit with Error;
- error branch: `setParticipantState` only at live conference with address me.

Marker: `LIME-CALLBACK-GUARD`.  
Expected: message `NotDelivered`, process alive.

---

## 6. Reproducing local SDK (scheme)

In app git (not SDK binaries):

- manifest of source archive hashes for required revision;
- list of submodule pins;
- deployment script for tree + patch overlay;
- build script for local Maven repo from official AAR + new `.so`.

**Do not** store full tree/NDK/AAR in git (hundreds of MB–GB).

Short pipeline:

1. Source archives **exactly** pin revision (upstream GitLab often unavailable from DC — archive set = only verified source).  
2. Unpack tree → apply patches → check markers.  
3. CMake presets `android-arm64` / `android-armv7`, NDK (tested r27c), install, strip.  
4. Replace `jni/<abi>/liblinphone.so` (+ plugin) in copy of official AAR → local maven repo.  
5. Build APK with `-PLinphoneSdkBuildDir=…`.  
6. Check markers in `.so` inside APK (`strings` / script).

Disk space for full SDK rebuild — on the order of several GB. Often enough to move already built stripped `.so` + rebuild only AAR wrapper.

---

## 7. Regression checklist after SDK/patch change

- [ ] APK starts without `UnsatisfiedLink` / SIGSEGV  
- [ ] Create **new** same-domain E2E room, messages in both directions Delivered  
- [ ] Meeting creation (A/V conference UI) without crash; at ICE — without ICE-CALLBACK-GUARD in normal path  
- [ ] Call with ICE/TURN  
- [ ] Group E2E + notification + push-wake after swipe  
- [ ] E2E to external domain without bundle → NotDelivered, without crash  
- [ ] Translation screen: engine visible if `libmsxmtrans` in build  

User-agent/log: `LinphoneSDK/5.6.0-alpha.64+2de96c4358` (or current pin).

---

## 8. Connection with server

Patches **do not** replace server requirements: GRUU, RegEvent, LIME URL from catalog, `fork-late`, conference factory.  
"New room Queued" regression — first check **SDK version in APK**, then server.
