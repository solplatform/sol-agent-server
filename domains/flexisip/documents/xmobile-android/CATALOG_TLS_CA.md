# Catalog TLS CA (pseudo-domains)

Собственный корневой CA для SIP TLS на **псевдо-доменах каталога** (`x.com` и т.п.).  
Публичный root вшит в APK (`assets/xmobile_catalog_root_ca.pem`) и применяется как `Core.rootCa` при старте Core (`CatalogRootCa`).

Серверная каноника и скрипты: **[xmobile-flexisip `deploy/ca/`](https://github.com/xrpchange/xmobile-flexisip/tree/main/deploy/ca)**.

## Правила

- В leaf-сертификатах только **DNS** (`subjectAltName=DNS:имя`). **Не** привязывать к IP: адреса из каталога меняются; имя — идентичность TLS.
- Маршрут на текущий IP — отдельно (каталог). Включение TLS-транспорта `:5061` — отдельный шаг; этот документ — только доверие к CA.
- Приватный ключ CA **никогда** не кладётся в APK и не коммитится.

## Клиент

1. Asset `xmobile_catalog_root_ca.pem` = копия `deploy/ca/root.crt.pem`.
2. При `startCore()`: копирование в `filesDir` → `core.rootCa = path`.
3. MDM restriction `rootCa` может переопределить путь после этого.

### TLS + каталог (имя vs IP)

Каталог маршрутизирует на **IP**, сертификат содержит только **DNS** псевдо-домена.  
Linphone проверяет CN против host из URI (`cname=…` в логе). Если registrar = `sip:IP:5061;transport=tls`, будет **`CN-mismatch`** и handshake упадёт (цепочка CA при этом уже ок).

Правильно для TLS (primary registrar **и** temporary backup call route):  
`sip:<domain>:5061;transport=tls;maddr=<hop_ip>` — имя для CN/SAN, `maddr` для TCP-хопа (RFC 3261).  
Код: `SipRegistrarDefaults.createCatalogHopAddress`. **Запрещено** для TLS подставлять `sip:<ip>` — на любом новом сервере/домене снова будет CN-mismatch.  
Proxy в настройках показывает эту URI как есть (не прятать).

LIME HTTPS — catalog `lime_server_url` как есть (без path/host `maddr` в account). Linphone SDK сам дописывает `;maddr=<node_ip>` в **path** HTTP-запроса; nginx relay location должен это принимать (см. `lime-catalog-domain.conf`). Host-level `maddr` (`https://host;maddr=ip/…`) для LIME HTTP не работает (`Could not create request`). SIP `maddr` остаётся на SIP URI.

Обновить asset после ротации CA:

```bash
# в xmobile-flexisip
bash deploy/scripts/sync-root-ca-to-android.sh
```
