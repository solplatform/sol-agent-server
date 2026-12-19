Шаг 9: Chat — заметки

- Conference: 127.0.0.1:6064, sip:conference-factory@<domain>, sip:conference-focus@<domain>; GRUU/RegEvent — шаг 4.
- Образ 1.2: VP8/libvpx, патчи no-ice-conference.py и wake-group-offline.py; state на volume, empty-chat-room-deletion=false; дубли fs:conference-focus@<domain> (HLEN>1) ломают Встречи.
- LIME: https://<domain>/lime-server/lime-server.php, Digest realm <domain>, nginx fastcgi.conf+SCRIPT_FILENAME (суффикс ;maddr=), MySQL lime, логи 2 суток.
