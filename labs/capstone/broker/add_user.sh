#!/bin/sh
# Usage: broker/add_user.sh <device-id>   Creates a random password and prints it once.
set -eu
cd "$(dirname "$0")"
case "$1" in *[!a-z0-9-]*|"") echo "use a-z, 0-9 and - only"; exit 1;; esac
PW="$(openssl rand -hex 16)"
umask 077; touch passwd
mosquitto_passwd -b passwd "$1" "$PW"
echo "$PW"
