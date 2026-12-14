Шаг 6: Сборка

```bash
git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin
go build -o xmobile-admin ./cmd/server
sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
```
