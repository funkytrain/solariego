"""Protección de solo lectura de las rutas del usuario (skill solariego).

Dos usos:

1. Hook PreToolUse de Claude Code para Bash, PowerShell, Write, Edit y NotebookEdit:

       python -I proteger.py --hook RUTA [RUTA ...]

   Lee por stdin el JSON del hook. Sale con 2 (la llamada se bloquea y Claude recibe el motivo) si
   la llamada puede escribir en una ruta protegida; con 0 si no.

2. Biblioteca: common.py usa `Protegidas` para su guarda de escritura.

Solo biblioteca estándar: el hook se ejecuta con el Python del sistema, sin el venv del registro.

Criterio para comandos de consola (Bash/PowerShell): si el comando nombra una ruta protegida, solo
se deja pasar si TODOS sus tramos (separados por | ; && || &) empiezan por una orden de lectura
conocida y no hay redirección de salida (>) ni subcomandos $( ) o ``. Todo lo demás se bloquea:
es preferible un falso positivo (el usuario ejecuta el comando a mano) a una escritura.
Límite conocido: un comando que llega a la ruta sin nombrarla (p. ej. `cd ~/Documents && rm -r x`)
no se detecta aquí; para eso están las otras capas (reglas deny y guarda de los scripts).
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata

# Órdenes que solo leen. Cualquier otra orden en un comando que nombra una ruta protegida bloquea.
LECTURA = {
    # bash / coreutils
    "ls", "dir", "cat", "head", "tail", "wc", "file", "stat", "du", "tree", "cd", "pwd", "echo",
    "printf", "cut", "grep", "egrep", "fgrep", "rg", "find", "less", "more", "md5sum", "sha1sum",
    "sha256sum", "test", "[", "realpath", "readlink", "basename", "dirname", "xxd", "od", "hexdump",
    "strings", "column", "nl", "tr", "true", "false", "type", "which", "sort", "pushd", "popd",
    # PowerShell (en minúsculas)
    "get-childitem", "gci", "get-content", "gc", "get-item", "gi", "get-itemproperty", "gp",
    "test-path", "resolve-path", "rvpa", "measure-object", "measure", "select-string", "sls",
    "select-object", "select", "where-object", "where", "?", "sort-object", "format-table", "ft",
    "format-list", "fl", "out-string", "get-filehash", "split-path", "join-path", "write-output",
    "write-host", "get-location", "set-location", "sl", "convertto-json", "convertfrom-json",
    "group-object", "get-acl", "get-unique",
}
# Opciones que convierten una orden de lectura en escritura.
OPCIONES_ESCRITURA = {
    "find": re.compile(r"\s-(delete|exec|execdir|ok|okdir|fprint0?|fprintf|fls)\b"),
    "sort": re.compile(r"\s(-o|--output)\b"),
}
REDIRECCIONES_INOCUAS = re.compile(r"\d?>&\d|\b2>\s*(/dev/null|\$null|nul)\b|\*>\s*\$null")


# ------------------------------------------------------------------ rutas
def a_windows(ruta: str) -> str:
    """Convierte /c/x, ~, $HOME, %VAR%, $env:VAR a una ruta de Windows utilizable."""
    r = ruta.strip().strip('"').strip("'")
    r = re.sub(r"\$env:(\w+)", lambda m: os.environ.get(m.group(1), m.group(0)), r, flags=re.I)
    r = os.path.expandvars(os.path.expanduser(r))
    m = re.match(r"^/([a-zA-Z])(/|$)", r)
    if m and os.name == "nt":
        r = f"{m.group(1).upper()}:/" + r[3:]
    return r


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def _largo(ruta: str) -> str:
    """Expande nombres cortos 8.3 (USUARI~1) usando el tramo más largo de la ruta que exista."""
    if os.name != "nt" or "~" not in ruta:
        return ruta
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        cabeza, cola = ruta, []
        while cabeza:
            if ctypes.windll.kernel32.GetLongPathNameW(cabeza, buf, 1024):
                return os.path.join(buf.value, *reversed(cola))
            nueva, ultimo = os.path.split(cabeza)
            if nueva == cabeza:
                break
            cabeza = nueva
            cola.append(ultimo)
    except Exception:
        pass
    return ruta


def _formas(ruta: str) -> set[str]:
    """Formas normalizadas (normcase) de una ruta: tal cual, real, larga y corta 8.3."""
    a = os.path.abspath(a_windows(ruta))
    formas = {a}
    try:
        formas.add(os.path.realpath(a))
    except OSError:
        pass
    if os.name == "nt":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(1024)
            for f in (ctypes.windll.kernel32.GetShortPathNameW, ctypes.windll.kernel32.GetLongPathNameW):
                if f(a, buf, 1024):
                    formas.add(buf.value)
        except Exception:
            pass
    return {_nfc(os.path.normcase(f)).rstrip("\\/") for f in formas}


def _claves(ruta: str) -> set[str]:
    """Fragmentos de texto que delatan la ruta dentro de un comando (ya normalizado)."""
    a = _nfc(os.path.abspath(a_windows(ruta))).replace("\\", "/").rstrip("/").lower()
    partes = [p for p in a.split("/") if p]
    claves = set()
    if len(partes) >= 2:
        claves.add("/".join(partes[-2:]))
    base = partes[-1] if partes else ""
    if len(base) >= 12:  # nombres largos (MIS_DOCUMENTOS_ARBOL, export-2026.gramps) también sueltos
        claves.add(base)
    return claves


class Protegidas:
    def __init__(self, rutas=()):
        self.rutas: list[str] = []
        self._formas: list[tuple[str, str]] = []
        self._claves: list[tuple[str, str]] = []
        for r in rutas:
            self.agregar(r)

    def agregar(self, ruta: str) -> None:
        self.rutas.append(ruta)
        self._formas += [(f, ruta) for f in _formas(ruta)]
        self._claves += [(c, ruta) for c in _claves(ruta)]

    def quitar(self, ruta: str) -> None:
        self.rutas = [r for r in self.rutas if r != ruta]
        self._formas = [x for x in self._formas if x[1] != ruta]
        self._claves = [x for x in self._claves if x[1] != ruta]

    def contiene(self, ruta, base: str | None = None) -> str | None:
        """Ruta protegida que contiene a `ruta`, o None. Sin E/S: apta para un audit hook."""
        r = a_windows(os.fspath(ruta) if not isinstance(ruta, bytes) else os.fsdecode(ruta))
        if base and not os.path.isabs(r):
            r = os.path.join(base, r)
        n = _nfc(os.path.normcase(_largo(os.path.abspath(r)))).rstrip("\\/")
        for f, original in self._formas:
            if n == f or n.startswith(f + os.sep):
                return original
        return None

    def nombrada_en(self, comando: str) -> str | None:
        t = normalizar_comando(comando)
        for c, original in self._claves:
            if c in t:
                return original
        return None


def normalizar_comando(comando: str) -> str:
    t = _nfc(comando).lower().replace("\\", "/")
    t = re.sub(r"/{2,}", "/", t)
    t = re.sub(r"(?<![\w.:])/([a-z])/", r"\1:/", t)  # /c/x -> c:/x
    return t


# ------------------------------------------------------------------ comandos
def motivo_comando(comando: str, prot: Protegidas) -> str | None:
    """Motivo de bloqueo de un comando de consola, o None si se permite."""
    ruta = prot.nombrada_en(comando)
    if not ruta:
        return None
    t = REDIRECCIONES_INOCUAS.sub(" ", normalizar_comando(comando))
    if ">" in t:
        return f"redirige la salida en un comando que nombra la ruta protegida {ruta}"
    if "$(" in t or "`" in t:
        return f"usa subcomandos $( ) o `` en un comando que nombra la ruta protegida {ruta}"
    for tramo in re.split(r"\|\||&&|[|;&\n]", t):
        tramo = tramo.strip().lstrip("({").strip()
        if not tramo:
            continue
        orden = tramo.split()[0].strip("\"'")
        orden = re.sub(r"\.exe$", "", orden.rsplit("/", 1)[-1])
        if orden not in LECTURA:
            return f"la orden '{orden}' no es de solo lectura y el comando nombra la ruta protegida {ruta}"
        pat = OPCIONES_ESCRITURA.get(orden)
        if pat and pat.search(" " + tramo):
            return f"'{orden}' con una opción que escribe, en un comando que nombra la ruta protegida {ruta}"
    return None


def motivo_hook(datos: dict, prot: Protegidas) -> str | None:
    herramienta = datos.get("tool_name", "")
    entrada = datos.get("tool_input") or {}
    if herramienta in ("Bash", "PowerShell"):
        return motivo_comando(str(entrada.get("command", "")), prot)
    if herramienta in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
        destino = entrada.get("file_path") or entrada.get("notebook_path")
        if destino:
            ruta = prot.contiene(destino, base=datos.get("cwd"))
            if ruta:
                return f"{herramienta} sobre {destino}, dentro de la ruta protegida {ruta}"
    return None


# ------------------------------------------------------------------ calibración ciega
def _calibraciones(registro: str) -> list[dict]:
    """Calibraciones con algo que esconder: [{bloqueadas: [...], raiz, permitidos: set, arbol}]."""
    base = os.path.join(registro, "validacion", "calibracion")
    res = []
    if not os.path.isdir(base):
        return res
    for arbol in os.listdir(base):
        p = os.path.join(base, arbol, "estado.json")
        try:
            with open(p, encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            continue
        if st.get("estado") not in ("propuesta", "activa"):
            continue
        c = {"arbol": arbol, "bloqueadas": [os.path.join(base, arbol, "secreto")], "raiz": None, "permitidos": set()}
        if st.get("estado") == "activa":
            c["bloqueadas"] += [b for b in st.get("bloqueadas") or [] if b]
            try:
                with open(st["permitidos"], encoding="utf-8") as f:
                    perm = json.load(f)
                c["raiz"], c["permitidos"] = perm.get("raiz"), {r.lower() for r in perm.get("rutas") or []}
            except (OSError, ValueError, KeyError):
                pass
        res.append(c)
    return res


def _dentro(ruta: str, base: str, cwd: str | None) -> bool:
    return Protegidas([base]).contiene(ruta, base=cwd) is not None


def _nombra(comando: str, ruta: str) -> bool:
    """Como Protegidas.nombrada_en, pero con límite de palabra tras la clave (arboles/principal no casa con
    arboles/principal-cal)."""
    t = normalizar_comando(comando)
    return any(re.search(re.escape(c) + r"(?=$|[/\s\"'*])", t) for c in _claves(ruta))


def motivo_calibracion(datos: dict, registro: str) -> str | None:
    cals = _calibraciones(registro)
    if not cals:
        return None
    herramienta = datos.get("tool_name", "")
    entrada = datos.get("tool_input") or {}
    cwd = datos.get("cwd")
    for c in cals:
        for b in c["bloqueadas"]:
            if herramienta == "Read":
                fp = entrada.get("file_path") or ""
                if _dentro(fp, b, cwd):
                    if c["raiz"] and _dentro(fp, c["raiz"], cwd):
                        rel = os.path.relpath(os.path.abspath(a_windows(fp)), os.path.abspath(a_windows(c["raiz"])))
                        if _nfc(rel).lower() in c["permitidos"]:
                            continue
                    return f"leer {fp}: está oculto durante la calibración ciega de '{c['arbol']}'"
            elif herramienta in ("Grep", "Glob"):
                p = entrada.get("path") or cwd or ""
                pat = entrada.get("pattern") or ""
                if _dentro(p, b, cwd) or _dentro(b, p, cwd) or (herramienta == "Glob" and _nombra(pat, b)):
                    return (f"{herramienta} sobre {p or pat} alcanza {b}, oculto durante la calibración ciega de "
                            f"'{c['arbol']}'. Busca en una carpeta más concreta (p. ej. projects/<slug>).")
            elif herramienta in ("Bash", "PowerShell"):
                if _nombra(str(entrada.get("command", "")), b):
                    return (f"el comando nombra {b}, oculto durante la calibración ciega de '{c['arbol']}'. Para "
                            "documentos permitidos usa gr.py tiles/crop con --doc <árbol>-cal.")
    return None


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--calibracion":
        datos = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        motivo = motivo_calibracion(datos, argv[1])
        if motivo:
            sys.stderr.buffer.write(f"BLOQUEADO (calibración ciega, solariego): {motivo}.\n".encode("utf-8"))
            sys.stderr.flush()
            return 2
        return 0
    if len(argv) < 2 or argv[0] != "--hook":
        sys.stderr.write("uso: proteger.py --hook RUTA [RUTA ...] | --calibracion REGISTRO  (JSON por stdin)\n")
        return 1
    datos = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    motivo = motivo_hook(datos, Protegidas(argv[1:]))
    if motivo:
        msg = (f"BLOQUEADO por la protección de solo lectura (solariego): {motivo}. "
               "Esas carpetas solo se leen: usa la herramienta Read o los scripts de gr.py. "
               "Si de verdad hace falta escribir ahí, pídeselo al usuario para que lo haga él.\n")
        sys.stderr.buffer.write(msg.encode("utf-8"))
        sys.stderr.flush()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
