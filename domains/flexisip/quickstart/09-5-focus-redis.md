Шаг 9: Conference focus и Redis

Conference-контейнер при старте сам регистрирует `sip:conference-focus@<domain>` → `sip:127.0.0.1:6064` в Redis (expire ~68 лет, сам не перерегистрируется).

Потеря данных Redis (нет volume/AOF, рестарт, `FLUSHALL`): `MESSAGE`/`SUBSCRIBE` на `conference-focus@<domain>` → `404 Not Found` (`No contact found`), клиент — «Unable to send chat message … subscription … errored out» / NotDelivered; 1:1 работает.

Лечение: `docker restart xmobile-flexisip-conference`, затем `redis-cli HLEN 'fs:conference-focus@<domain>'` = 1. Профилактика — шаг 3 (volume + AOF).
