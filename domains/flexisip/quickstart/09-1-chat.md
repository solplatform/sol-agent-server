Step 9: Conference (groups, Meetings)

```bash
curl -fsSL -o /tmp/setup-conference.sh https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/setup-conference.sh
sudo bash /tmp/setup-conference.sh <domain> <public-ip>
```

Container `xmobile-flexisip-conference` (image 1.2): `127.0.0.1:6064`, registers `conference-focus` in Redis, state on volume.
