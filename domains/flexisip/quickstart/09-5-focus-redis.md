Step 9: Conference focus and Redis

The conference container registers `sip:conference-focus@<domain>` → `sip:127.0.0.1:6064` in Redis on startup (expire ~68 years, does not re-register itself).

Redis data loss (no volume/AOF, restart, `FLUSHALL`): `MESSAGE`/`SUBSCRIBE` on `conference-focus@<domain>` → `404 Not Found` (`No contact found`), client — "Unable to send chat message … subscription … errored out" / NotDelivered; 1:1 works.

Remedy: `docker restart xmobile-flexisip-conference`, then `redis-cli HLEN 'fs:conference-focus@<domain>'` = 1. Prevention — step 3 (volume + AOF).
