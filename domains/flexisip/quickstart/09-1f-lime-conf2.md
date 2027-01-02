Step 9: LIME — config (2/4)

```bash
sudo tee -a /etc/xmobile-lime/lime-server.conf >/dev/null <<EOF
define("LIME_DB_HOST", "127.0.0.1");
define("LIME_DB_USER", "lime");
define("LIME_DB_PASSWORD", "<flexisip-password>");
define("DIGEST_AUTH", true);
define("CLIENT_CERT_AUTH", false);
define("AUTH_NONCE_KEY", "$(openssl rand -hex 16)");
define("MIN_NONCE_VALIDITY_PERIOD", 10);
define("lime_logLevel", LogLevel::MESSAGE);
define("lime_logDomain", "LIME");
define("lime_logFile", "/var/opt/belledonne-communications/log/lime-server/lime-<domain>.log");
EOF
```
