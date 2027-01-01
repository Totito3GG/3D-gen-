"""Application locale du Projet 6 : python app.py (ou double-clic sur Lancer.bat)

Ouvre le site sur http://localhost:8006, avec la creation d'objets 3D. Le serveur n'ecoute que sur cet ordinateur,
et les photos restent dans le dossier objets/, ignore par Git.
"""
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import unicodedata
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
OBJETS = ROOT / "objets"
PORT = int(os.environ.get("PROJET6_PORT", 8006))
PHOTOS, VIDEOS = {".jpg", ".jpeg", ".png"}, {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
IDENT = re.compile(r"[a-z0-9-]{1,60}")
verrou, travail = threading.Lock(), {"id": None, "proc": None}


def lire(ident):
    for _ in range(20):
        try:
            return json.loads((OBJETS / ident / "etat.json").read_text(encoding="utf8"))
        except (PermissionError, json.JSONDecodeError):
            time.sleep(.05)
        except FileNotFoundError:
            return None
    return None


def ecrire(ident, **champs):
    d = OBJETS / ident
    e = (lire(ident) or {}) | champs
    tmp = d / "etat_app.tmp"
    tmp.write_text(json.dumps(e, indent=2, ensure_ascii=False), encoding="utf8")
    for _ in range(20):
        try:
            os.replace(tmp, d / "etat.json")
            return e
        except PermissionError:
            time.sleep(.05)


def manque():
    """Ce qui manque pour creer un objet, en clair."""
    out = [f"le module Python {m}" for m in ("numpy", "torch", "PIL", "pycolmap", "imageio_ffmpeg", "matplotlib") if not find_spec(m)]
    if not list((ROOT / "outils").glob("brush*/**/brush_app*")):
        out.append("Brush")
    if not shutil.which("node") or not (ROOT / "outils/node_modules/@playcanvas/splat-transform").exists():
        out.append("Node.js et splat-transform")
    return out


def en_cours():
    """Identifiant de l'objet en creation. Un programme qui a deja ecrit son resultat a quelques secondes pour se fermer."""
    p = travail["proc"]
    if not p or p.poll() is not None:
        return None
    if (lire(travail["id"]) or {}).get("etat") != "cours":
        try:
            p.wait(15)
            return None
        except subprocess.TimeoutExpired:
            pass
    return travail["id"]


def surveiller(ident, proc, journal):
    proc.wait()
    journal.close()
    e = lire(ident)
    if e and e["etat"] == "cours":  # le programme s'est arrete sans rien ecrire
        ecrire(ident, etat="erreur", erreur=f"La création s'est arrêtée. Le détail est dans objets/{ident}/journal.txt.")


def arreter(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGTERM)
    proc.wait(10)


class Serveur(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def local(self):
        """Refuse une requete venue d'un autre site ouvert dans le navigateur."""
        hotes = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
        origine = self.headers.get("Origin")
        return self.headers.get("Host") in hotes and (origine is None or origine.removeprefix("http://") in hotes)

    def repondre(self, code, objet):
        b = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        if code >= 400:
            self.close_connection = True
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(b)

    def fichier(self, chemin):
        """Seuls le site, les resultats, les PDF et les pages des objets sont servis ; jamais les photos ni le code."""
        p = (ROOT / chemin).resolve()
        try:
            r = p.relative_to(ROOT).as_posix()
        except ValueError:
            return self.repondre(404, {"erreur": "introuvable"})
        ok = r.startswith(("demo/", "results/")) or re.fullmatch(r"report/[\w-]+\.pdf", r) or re.fullmatch(r"objets/[a-z0-9-]+/(scene\.html|vignette\.jpg)", r)
        if not ok or not p.is_file():
            return self.repondre(404, {"erreur": "introuvable"})
        taille, debut = p.stat().st_size, 0
        fin = taille - 1
        plage = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if plage and int(plage[1]) < taille:  # la video en a besoin pour avancer
            debut, fin = int(plage[1]), min(int(plage[2] or fin), fin)
        typ = {".js": "text/javascript", ".woff2": "font/woff2"}.get(p.suffix) or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self.send_response(206 if plage else 200)
        self.send_header("Content-Type", typ + ("; charset=utf-8" if typ.startswith("text/") else ""))
        self.send_header("Content-Length", str(fin - debut + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if plage:
            self.send_header("Content-Range", f"bytes {debut}-{fin}/{taille}")
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(debut)
            reste = fin - debut + 1
            while reste and (bloc := f.read(min(1 << 20, reste))):
                self.wfile.write(bloc)
                reste -= len(bloc)

    def do_GET(self):
        if not self.local():
            return self.repondre(403, {"erreur": "refusé"})
        u = unquote(urlsplit(self.path).path)
        if u in ("/", "/demo", "/demo/"):
            self.send_response(302)
            self.send_header("Location", "/demo/index.html")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if u == "/api/etat":
            return self.repondre(200, {"manque": manque(), "cours": en_cours()})
        if u == "/api/objets":
            l = [e for d in OBJETS.iterdir() if d.is_dir() and (e := lire(d.name))] if OBJETS.exists() else []
            return self.repondre(200, sorted((e for e in l if e["etat"] != "reception"), key=lambda e: e["cree"], reverse=True))
        try:
            self.fichier(u.lstrip("/"))
        except (ConnectionError, TimeoutError):
            pass

    def do_POST(self):
        if not self.local():
            return self.repondre(403, {"erreur": "refusé"})
        u = urlsplit(self.path).path
        if u == "/api/objets":
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 10000)))
                nom = " ".join(str(d["nom"]).split())[:60]
            except (ValueError, KeyError, TypeError):
                return self.repondre(400, {"erreur": "Demande invalide."})
            if not nom:
                return self.repondre(400, {"erreur": "Donnez un nom à l'objet."})
            base = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()).strip("-")[:40] or "objet"
            ident = f"{base}-{secrets.token_hex(3)}"
            (OBJETS / ident / "bruts").mkdir(parents=True)
            ecrire(ident, id=ident, nom=nom, cree=time.strftime("%Y-%m-%dT%H:%M:%S"), etat="reception", etape=0, progression=0, detail="",
                   qualite="rapide" if d.get("qualite") == "rapide" else "normale")
            return self.repondre(200, {"id": ident})
        m = re.fullmatch(r"/api/objets/([a-z0-9-]{1,60})/(lancer|annuler)", u)
        if not m or not lire(m[1]):
            return self.repondre(404, {"erreur": "Objet introuvable."})
        ident = m[1]
        with verrou:
            if m[2] == "annuler":
                if en_cours() == ident:
                    ecrire(ident, etat="annule")
                    arreter(travail["proc"])
                    ecrire(ident, etat="annule")
                return self.repondre(200, {})
            if manque():
                return self.repondre(409, {"erreur": "Il manque : " + ", ".join(manque()) + "."})
            if en_cours():
                return self.repondre(409, {"erreur": "Un autre objet est en cours de création."})
            journal = open(OBJETS / ident / "journal.txt", "w", encoding="utf8")
            options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
            ecrire(ident, etat="cours", etape=0, progression=0, erreur=None, debut=time.time())
            proc = subprocess.Popen([sys.executable, "-u", "-m", "src.objet", ident], cwd=ROOT, stdout=journal, stderr=subprocess.STDOUT,
                                    env={**os.environ, "PYTHONIOENCODING": "utf8"}, **options)
            travail.update(id=ident, proc=proc)
            threading.Thread(target=surveiller, args=(ident, proc, journal), daemon=True).start()
        self.repondre(200, {})

    def do_PUT(self):
        """Un fichier par requete, ecrit directement sur le disque."""
        m = re.fullmatch(r"/api/objets/([a-z0-9-]{1,60})/fichiers/(\d{1,4})(\.[a-z0-9]{2,5})", urlsplit(self.path).path)
        if not self.local() or not m or (lire(m[1]) or {}).get("etat") != "reception":
            return self.repondre(403, {"erreur": "refusé"})
        taille, limite = int(self.headers.get("Content-Length", 0)), (60 << 20) if m[3] in PHOTOS else (4 << 30)
        if m[3] not in PHOTOS | VIDEOS or not 0 < taille <= limite:
            return self.repondre(415, {"erreur": "Fichier trop gros ou format non accepté."})
        with open(OBJETS / m[1] / "bruts" / f"{int(m[2]):04d}{m[3]}", "wb") as f:
            while taille and (bloc := self.rfile.read(min(1 << 20, taille))):
                f.write(bloc)
                taille -= len(bloc)
        self.repondre(200, {})


def main():
    OBJETS.mkdir(exist_ok=True)
    for d in OBJETS.iterdir():
        if d.is_dir() and (e := lire(d.name)) and e["etat"] == "cours":  # l'application a ete fermee pendant une creation
            ecrire(d.name, etat="erreur", erreur="L'application a été fermée pendant la création.")
    s = ThreadingHTTPServer(("127.0.0.1", PORT), Serveur)
    url = f"http://localhost:{PORT}"
    print(f"Projet 6 : {url}\nLaisser cette fenetre ouverte. Ctrl+C pour arreter.")
    if x := manque():
        print("Creation d'objets indisponible. Il manque :", ", ".join(x))
    if "--sans-navigateur" not in sys.argv:
        webbrowser.open(url)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if en_cours():
            arreter(travail["proc"])


if __name__ == "__main__":
    main()
