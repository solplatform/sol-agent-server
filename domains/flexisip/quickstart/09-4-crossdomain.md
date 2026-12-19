Шаг 9: Междоменный чат — проверено

- LIME только xmobile-lime (lime-server 1.3 + hooks/federation); сток → "has no key bundle". cert-path=null (не ''), CA=system+XMobile root, после правок restart php-fpm.
- Federation: POST https://<peer>/lime-server/lime-server.php, общий LIME_FOREIGN_SHARED_SECRET; без списков/каталога.
- Peer обязан иметь regevent :6065: без него SUBSCRIBE Event: reg → 503, с ним → 200 Ok.
- Проверено 19.12: sip.solplatform.pro ↔ sip.PLACEHOLDER_PROD_SERVER работает.
- Stale 1:1 (Queued/no participants): удалить/создать чат; RECYCLE_CHAT — xmobileDebug, pm clear нельзя.
