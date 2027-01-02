Step 9: Cross-domain chat — verified

- LIME: xmobile-lime (1.3 + hooks/federation), not stock → "has no key bundle"; cert-path=null, CA=system+XMobile, restart php-fpm.
- Federation: POST https://<peer>/lime-server/lime-server.php, shared LIME_FOREIGN_SHARED_SECRET; without lists/catalog.
- Peer must have regevent :6065: without it SUBSCRIBE reg → 503, with it → 200.
- Verified 20.12: E2E chat between two domains (new room is created on both nodes).
- Reinstall/new GRUU: old 1:1 → old conf-id/GRUU → 404/603; delete/recreate on both (RECYCLE_CHAT — debug, pm clear not allowed).
