#!/bin/sh
# Creates a private lab CA and a broker certificate. LAB USE ONLY.
set -eu
cd "$(dirname "$0")"; mkdir -p certs; cd certs; umask 077
DAYS="${1:-30}"
[ -f ca.key ] || openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt \
  -days 365 -subj "/CN=Course Lab CA" -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=localhost"
printf 'subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\n' > ext.cnf
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out server.crt -days "$DAYS" -extfile ext.cnf
rm -f server.csr ext.cnf
echo "Done. The broker certificate is valid for $DAYS day(s)."
