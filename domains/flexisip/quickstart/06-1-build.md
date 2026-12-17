Шаг 6: Сборка

```bash
test -d xmobile-admin/.git || git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin && git pull --ff-only 2>/dev/null || true
go build -o xmobile-admin ./cmd/server
sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
id -u xmobile >/dev/null 2>&1 || sudo useradd --system --no-create-home --shell /usr/sbin/nologin xmobile
```
