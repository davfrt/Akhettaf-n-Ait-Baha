#!/usr/bin/env python3
"""Sert le jeu aux PC du même réseau local (et seulement à eux).

    python tools/serve_lan.py            # port 8000
    python tools/serve_lan.py 8080       # autre port

- Écoute sur l'adresse de la carte réseau qui mène à Internet (celle de la route par défaut).
- N'accepte que les clients du même sous-réseau que cette carte, plus ce PC lui-même : si l'adresse du PC est
  publique (réseau d'entreprise ou d'école), un simple `python -m http.server` serait joignable depuis Internet.
- Ne sert que le jeu : refuse les fichiers et dossiers cachés (.git…) et le dossier tools/.
- Affiche l'adresse à ouvrir sur les autres PC.
"""
import ipaddress
import socket
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BLOCKED_TOP = {"tools"}


def local_network():
    """Adresse IPv4 de la carte qui porte la route par défaut, et son sous-réseau."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))          # aucun paquet envoyé : sert juste à choisir l'interface sortante
        ip = s.getsockname()[0]
    finally:
        s.close()
    prefix = 24
    if sys.platform == "win32":               # longueur de préfixe réelle de cette adresse
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  f"(Get-NetIPAddress -IPAddress {ip}).PrefixLength"],
                                 capture_output=True, text=True, timeout=10).stdout.strip()
            prefix = int(out.splitlines()[-1])
        except Exception:
            pass
    return ip, ipaddress.ip_network(f"{ip}/{prefix}", strict=False)


class GameHandler(SimpleHTTPRequestHandler):
    allowed = None   # sous-réseau autorisé

    def _client_ok(self):
        addr = ipaddress.ip_address(self.client_address[0])
        return addr.is_loopback or addr in self.allowed

    def _path_ok(self):
        parts = [p for p in unquote(urlsplit(self.path).path).split("/") if p]
        if any(p.startswith(".") for p in parts):
            return False
        return not (parts and parts[0] in BLOCKED_TOP)

    def _guard(self):
        if not self._client_ok():
            self.send_error(403, "Réservé au réseau local")
            return False
        if not self._path_ok():
            self.send_error(404)
            return False
        return True

    def do_GET(self):
        if self._guard():
            super().do_GET()

    def do_HEAD(self):
        if self._guard():
            super().do_HEAD()

    def end_headers(self):                     # toujours revérifier : chaque modif arrive au rechargement
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def list_directory(self, path):            # pas de listing de dossiers
        self.send_error(404)
        return None


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    ip, net = local_network()
    GameHandler.allowed = net
    httpd = ThreadingHTTPServer((ip, port), partial(GameHandler, directory=str(ROOT)))
    # le jeu reste aussi joignable sur ce PC via localhost
    local = ThreadingHTTPServer(("127.0.0.1", port), partial(GameHandler, directory=str(ROOT)))
    import threading
    threading.Thread(target=local.serve_forever, daemon=True).start()
    print(f"Taxi n'Ait Baha — sur les PC du réseau local : http://{ip}:{port}/")
    print(f"Sur ce PC : http://localhost:{port}/")
    print(f"Accès limité au sous-réseau {net} ; Ctrl+C pour arrêter.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
