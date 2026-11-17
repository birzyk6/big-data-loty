#!/bin/sh
# Keep the server key inside Docker. Only the public CA is exported to Python.
set -eu
if [ ! -s /tls/server.pem ]; then
  umask 077
  cd "$(mktemp -d)"
  openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj /CN=Flights-Local-CA \
    -keyout ca.key -out ca.pem
  openssl req -newkey rsa:2048 -nodes -subj /CN=localhost -keyout server.key -out server.csr
  printf '%s\n' 'subjectAltName=DNS:localhost,IP:127.0.0.1' 'extendedKeyUsage=serverAuth,clientAuth' > extensions
  openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 825 \
    -extfile extensions -out server.crt
  cat server.crt server.key > /tls/server.tmp
  chown mongodb:mongodb /tls/server.tmp
  install -m 644 ca.pem /tls/ca.pem
  mv /tls/server.tmp /tls/server.pem
  rm ca.key server.key
fi
install -m 644 /tls/ca.pem /client/ca.pem
