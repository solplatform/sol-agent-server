Шаг 9: Междоменный чат

- Оба узла: LIME https://<domain>/lime-server/lime-server.php + regevent :6065 (шаг 4); без regevent SUBSCRIBE reg → 503.
- LIME federation: общий секрет + generic lime-catalog-federation.php; cert-path=null (не ''), иначе `Unable to set local cert chain file ''`; CA=system+XMobile root; потом restart php-fpm.
- Stale 1:1 FlexisipChat (Queued/no participants, старый conf-id): удалить/создать чат заново на обоих (RECYCLE_CHAT — только xmobileDebug; pm clear нельзя).
- Успех: `Federation POST for <peer>` → `Got getPeerBundle` → `1 key bundles` → `InProgress → Delivered`.
