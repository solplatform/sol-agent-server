Step 9: Chat — notes

- Conference: 127.0.0.1:6064, sip:conference-factory@<domain>, sip:conference-focus@<domain>; RegEvent :6065 — step 4 (required on both nodes).
- Image 1.2: VP8/libvpx, patches no-ice-conference.py and wake-group-offline.py; state on volume, empty-chat-room-deletion=false; duplicate focus (HLEN>1) breaks Meetings.
- LIME: sources github.com/solplatform/xmobile-lime (src/*.php → /var/www/xmobile-lime): hooks+federation patches, do not install stock. HTTPS /lime-server/lime-server.php, Digest realm <domain>, nginx fastcgi.conf+SCRIPT_FILENAME, MySQL lime, logs for 2 days.
