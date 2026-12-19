Шаг 9: Chat — заметки

- Conference: 127.0.0.1:6064, sip:conference-factory@<domain>, sip:conference-focus@<domain>; RegEvent :6065 — шаг 4 (нужен на обоих узлах).
- Образ 1.2: VP8/libvpx, патчи no-ice-conference.py и wake-group-offline.py; state на volume, empty-chat-room-deletion=false; дубли focus (HLEN>1) ломают Встречи.
- LIME: xmobile-lime (github.com/solplatform/xmobile-lime; зеркало download/flexisip/xmobile-lime.tar.gz): патчи hooks+federation, сток не ставить. HTTPS /lime-server/lime-server.php, Digest realm <domain>, nginx fastcgi.conf+SCRIPT_FILENAME, MySQL lime, логи 2 суток.
