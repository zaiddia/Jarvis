"""Compila las partes sin Android (WebSocket, Gmail, enchufes) y las prueba contra servidores de mentira. python android/pruebas/puras.py"""
import asyncio
import base64
import json
import os
import socket
import socketserver
import subprocess
import tempfile
import threading

import websockets

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTE = os.path.join(AQUI, "..", "app", "src", "main", "java", "co", "zaiddia", "jarvis")
b = lambda t: base64.b64encode(t.encode()).decode()      # noqa: E731
C12 = ("From: =?UTF-8?B?" + b("Rectoría") + "?= <rector@x.co>\r\nTo: profe@gmail.com\r\nSubject: =?UTF-8?Q?Reuni=C3=B3n_de?=\r\n =?UTF-8?B?" + b(" área") + "?=\r\nDate: Wed, 30 Dec 2026 08:00:00 -0500\r\nMessage-ID: <a1@x>\r\n"
       "MIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"AA\"\r\n\r\n--AA\r\nContent-Type: multipart/alternative; boundary=BB\r\n\r\n--BB\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
       "Ma=C3=B1ana hay reuni=\r\n=C3=B3n a las 7.\r\nTraer el acta.\r\n--BB\r\nContent-Type: text/html; charset=UTF-8\r\n\r\n<p>no</p>\r\n--BB--\r\n--AA\r\nContent-Type: application/pdf; name=\"=?UTF-8?B?" + b("acta número 3.pdf") + "?=\"\r\n"
       "Content-Disposition: attachment\r\nContent-Transfer-Encoding: base64\r\n\r\nAAAA\r\n--AA--\r\n").encode()
C9 = ("From: a@b.co\r\nSubject: Hola\r\nContent-Type: text/html; charset=ISO-8859-1\r\nContent-Transfer-Encoding: base64\r\n\r\n" + base64.b64encode("<style>x</style><p>Hola profe,</p><div>la nota es 4 &gt; 3 &#38; ya</div>".encode("latin-1")).decode() + "\r\n").encode()
enviado, enchufe = [], {"1": 0}


class Imap(socketserver.StreamRequestHandler):
    def handle(self):
        w = lambda x: self.wfile.write(x if isinstance(x, bytes) else x.encode())      # noqa: E731
        w("* OK Gimap\r\n")
        for ln in self.rfile:
            i, o = ln.decode().strip().split(" ", 1)
            if o.startswith("LOGIN"):
                w(f"{i} OK\r\n" if o == 'LOGIN "profe@gmail.com" "abcdefgh"' else f"{i} NO [AUTHENTICATIONFAILED] Invalid credentials\r\n")
            elif o.startswith("UID SEARCH"):
                w(f"* SEARCH 9 12\r\n{i} OK\r\n")
            elif "HEADER.FIELDS" in o:
                for u, c, f in ((9, C9, "\\Seen"), (12, C12, "")):
                    h = c.split(b"\r\n\r\n")[0] + b"\r\n\r\n"
                    w(f"* 1 FETCH (UID {u} FLAGS ({f}) BODY[HEADER.FIELDS (FROM SUBJECT DATE)] {{{len(h)}}}\r\n")
                    w(h)
                    w(")\r\n")
                w(f"{i} OK\r\n")
            elif o.startswith("UID FETCH"):
                c = C12 if " 12 " in o else C9
                w(f"* 1 FETCH (UID 1 BODY[]<0> {{{len(c)}}}\r\n")
                w(c)
                w(f")\r\n{i} OK\r\n")
            else:
                assert o == "EXAMINE INBOX", o
                w(f"{i} OK\r\n")


class Smtp(socketserver.StreamRequestHandler):
    def handle(self):
        w = lambda x: self.wfile.write(x.encode() + b"\r\n")      # noqa: E731
        w("220 hola")
        cuerpo = None
        for ln in self.rfile:
            t = ln.decode().rstrip("\r\n")
            if cuerpo is not None:
                if t == ".":
                    enviado.append("\n".join(cuerpo))
                    cuerpo = None
                    w("250 ok")
                else:
                    cuerpo.append(t)
            elif t.startswith("EHLO"):
                w("250-hola")
                w("250 AUTH PLAIN")
            elif t.startswith("AUTH"):
                w("235 ok" if base64.b64decode(t.split()[2]) == b"\0profe@gmail.com\0abcdefgh" else "535 no")
            elif t == "DATA":
                cuerpo = []
                w("354 va")
            elif t == "QUIT":
                return
            else:
                w("250 ok")


class Enchufe(socketserver.StreamRequestHandler):
    def handle(self):
        j = json.loads(self.rfile.readline())
        self.wfile.write(b'{"cmd":10,"pv":0,"msg":{}}\r\n')       # un aviso antes de la respuesta
        if j["cmd"] == 3:
            enchufe.update(j["msg"]["data"])
            r = {"cmd": 3, "res": 0}
        else:
            r = {"cmd": 2, "res": 0, "msg": {"attr": [1], "data": enchufe}}
        self.wfile.write(json.dumps(r, separators=(",", ":")).encode() + b"\r\n")


async def vivo(c):
    async for t in c:
        if t == "partido":
            await c.ping()
            await c.send(["uno", "dos", "tres"])
        elif t == "adiós":
            await c.close(1008, "clave mala")
        else:
            await c.send("eco " + t)


def pone(h):
    s = socketserver.ThreadingTCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


def main():
    lp = asyncio.new_event_loop()
    threading.Thread(target=lp.run_forever, daemon=True).start()

    async def abre():
        import http
        return await websockets.serve(vivo, "127.0.0.1", 0, max_size=None, process_request=lambda c, r: None if r.path.startswith("/vivo") else c.respond(http.HTTPStatus.FORBIDDEN, "no"))
    srv = asyncio.run_coroutine_threadsafe(abre(), lp).result(10)
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.bind(("0.0.0.0", 0))
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["javac", "-encoding", "UTF-8", "-d", t] + [os.path.join(FUENTE, x + ".java") for x in ("Ws", "Correo", "Casa", "Puerta", "Llaves")] + [os.path.join(AQUI, "Puras.java")], check=True)
        r = subprocess.run(["java", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-cp", t, "co.zaiddia.jarvis.Puras", str(list(srv.sockets)[0].getsockname()[1]), str(pone(Imap)), str(pone(Smtp)), str(pone(Enchufe)), str(u.getsockname()[1])],
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
    print(r.stdout, r.stderr[-1500:] if r.returncode else "")
    assert r.returncode == 0 and "TODO BIEN" in r.stdout
    c = enviado[0]
    assert "In-Reply-To: <a1@x>" in c and base64.b64decode(c.split("\n\n")[1]).decode() == "Hola Rosa:\n.\nVa el informe." and b("Notas del período") in c


if __name__ == "__main__":
    main()
