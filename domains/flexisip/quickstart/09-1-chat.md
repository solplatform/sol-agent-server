Шаг 9: Установка Conference + LIME (E2E)

Conference 1.2: VP8/libvpx, wake-offline, no-ICE focus, состояние на volume, `empty-chat-room-deletion=false`. LIME — pinned xmobile-lime (lime-server 1.3 + патчи federation hooks; не сток upstream), HTTPS, Digest, логи 2 суток.

```bash
curl -fsSL https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/setup-conference.sh | sudo bash -s -- <domain> <public-ip>
curl -fsSL https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/setup-lime.sh | sudo bash -s -- <domain> <flexisip-password>
```
