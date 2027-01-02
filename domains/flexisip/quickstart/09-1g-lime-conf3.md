Step 9: LIME — config (3/4)

```bash
sudo tee -a /etc/xmobile-lime/lime-server.conf >/dev/null <<EOF
define("lime_accessLogFile", "/var/opt/belledonne-communications/log/lime-server/lime-<domain>.access.log");
define("LIME_FOREIGN_SHARED_SECRET", "xmobile-xcom-lime-fed-lab-2026");
define("LIME_CATALOG_CAFILE", "/etc/xmobile-lime/cafile.pem");
define("LIME_LOCAL_DOMAINS", array("<domain>"));
include "/var/www/xmobile-lime/lime-catalog-federation.php";
?>
EOF
```
