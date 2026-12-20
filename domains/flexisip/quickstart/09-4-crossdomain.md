Шаг 9: Междоменный чат — проверено

- LIME: xmobile-lime (1.3 + hooks/federation), не сток → "has no key bundle"; cert-path=null, CA=system+XMobile, restart php-fpm.
- Federation: POST https://<peer>/lime-server/lime-server.php, общий LIME_FOREIGN_SHARED_SECRET; без списков/каталога.
- Peer обязан иметь regevent :6065: без него SUBSCRIBE reg → 503, с ним → 200.
- Проверено 20.12: sip.solplatform.pro ↔ sip.PLACEHOLDER_PROD_SERVER E2E-чат (новая комната на PLACEHOLDER_PROD_SERVER).
- Переустановка/новый GRUU: старые 1:1 → старый conf-id/GRUU → 404/603; удалить/создать на обоих (RECYCLE_CHAT — debug, pm clear нельзя).
