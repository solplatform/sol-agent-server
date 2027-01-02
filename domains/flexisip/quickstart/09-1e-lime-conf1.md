Step 9: LIME — config (1/4)

```bash
sudo tee /etc/xmobile-lime/lime-server.conf >/dev/null <<EOF
<?php
define("curveIds", array(CurveId::CURVE25519 => "lime"));
define("AUTH_DB_HOST", "127.0.0.1");
define("AUTH_DB_USER", "lime");
define("AUTH_DB_PASSWORD", "<flexisip-password>");
define("AUTH_DB_NAME", "xmobile_sip");
define("AUTH_QUERY", "SELECT password, algorithm FROM accounts WHERE login=? AND domain=? AND activated=1 AND deleted_at IS NULL LIMIT 1");
define("USE_PERSISTENT_CONNECTIONS", false);
define("DOMAIN_AS_AUTH_REALM", false);
define("AUTH_REALM", "<domain>");
EOF
```
