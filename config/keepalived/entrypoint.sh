#!/bin/sh
set -e

# Jalankan daemon VRRP Keepalived di background (tidak menghentikan VIP jika kernel membatasi multicast)
keepalived --dont-fork --log-console -f /etc/keepalived/keepalived.conf &

# Jalankan VIP Active-Backup proxy di foreground
exec nginx -g 'daemon off;'
