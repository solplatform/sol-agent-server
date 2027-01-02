Step 6.1: Geo hierarchy (SxGeoCity_hierarchy.json)

```bash
cd "$HOME/xmobile-admin"
go build -o /tmp/build-geo-list ./cmd/build-geo-list
sudo /tmp/build-geo-list /opt/xmobile/admin/geo/SxGeo_Info
sudo chown -R xmobile:xmobile /opt/xmobile/admin/geo
ls -lh /opt/xmobile/admin/geo/SxGeoCity_hierarchy.json
```
