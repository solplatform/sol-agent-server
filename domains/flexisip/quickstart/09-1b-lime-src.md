Step 9: LIME — source code (github.com/solplatform/xmobile-lime)

```bash
curl -fsSL -o /tmp/lime.tgz https://github.com/solplatform/xmobile-lime/archive/refs/heads/main.tar.gz
rm -rf /tmp/lime-src && mkdir -p /tmp/lime-src && tar -xzf /tmp/lime.tgz -C /tmp/lime-src --strip-components=1
sudo cp -a /tmp/lime-src/src/. /var/www/xmobile-lime/
sudo ln -sfn ../lime-server.php /var/www/xmobile-lime/lime-server/lime-server.php
cd /var/www/xmobile-lime && grep -q lime_catalog_outbound_credentials lime.php && grep -q lime_catalog_inbound_hash authenticated_lime.php && echo hooks_ok
```
