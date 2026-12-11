"""Capa común de la skill solariego: rutas del registro, protección de solo lectura y HTTP.

Protección (sección "protección"): toda escritura de los scripts pasa por `comprobar_escritura()` y,
además, un audit hook de Python bloquea open() para escribir, mkdir, remove, rename, copias, etc.
dentro de las rutas protegidas que declaran los config.local.yaml de los árboles.

HTTP (heredado de genealogia-es-it):

Every network call goes through `get()`, which:
  * sends an honest, generic User-Agent (no user data);
  * checks robots.txt and refuses if the site excludes Claude/Anthropic agents or our tool;
  * enforces a per-host minimum interval, persisted across processes;
  * caches responses on disk;
  * detects 429s and CAPTCHA/challenge pages, records a local block so that we
    do NOT keep hitting a host that is blocking us (on loc.gov every request
    during a block resets the countdown).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

MARCADOR = ".registro-genealogia"  # archivo que `gr.py registro-nuevo` deja en la raíz de cada registro
ROOT_POR_DEFECTO = Path(r"C:\genealogia")


def _raiz() -> Path:
    """Registro: GENEALOGIA_ROOT si está; si no, la primera carpeta con el marcador desde la actual hacia arriba;
    si no, C:\\genealogia."""
    env = os.environ.get("GENEALOGIA_ROOT")
    if env:
        return Path(env)
    try:
        aqui = Path.cwd().resolve()
        for p in (aqui, *aqui.parents):
            if (p / MARCADOR).is_file():
                return p
    except OSError:
        pass
    return ROOT_POR_DEFECTO


ROOT = _raiz()
CACHE = ROOT / ".cache"
HTTP_CACHE = CACHE / "http"
STATE = CACHE / "state.json"

TOOL_TOKEN = "genealogy-research-skill"
USER_AGENT = f"{TOOL_TOKEN}/0.1 (AI-assisted genealogy research agent; Claude)"
# robots.txt groups that we treat as applying to us.
ROBOTS_TOKENS = [TOOL_TOKEN, "Claude-User", "ClaudeBot", "Claude-Web", "anthropic-ai", "*"]

# Minimum seconds between requests to a host (documented limits, with margin).
MIN_INTERVAL = {
    "www.loc.gov": 6.5,          # loc.gov legal page: max 10 req/min
    "tile.loc.gov": 1.0,
    "archive.org": 1.0,
    "1950census.archives.gov": 1.5,  # robots Crawl-delay: 1
    "nara-1950-census.s3.us-east-2.amazonaws.com": 0.3,
    "catalog.archives.gov": 1.0,
    "query.wikidata.org": 1.0,
    "www.wikidata.org": 1.0,
}
DEFAULT_INTERVAL = 2.0
# Hosts whose operators document these endpoints for programmatic use (API docs / bot policies).
DOCUMENTED_APIS = {
    "www.loc.gov", "tile.loc.gov",                      # loc.gov/apis
    "archive.org",                                      # archive.org/developers (bots page)
    "1950census.archives.gov", "catalog.archives.gov",  # archives.gov/developer
    "nara-1950-census.s3.us-east-2.amazonaws.com",      # AWS Open Data registry
    "query.wikidata.org", "www.wikidata.org",           # Wikidata:Data_access
}
BLOCK_MINUTES = {"www.loc.gov": 75, "tile.loc.gov": 75}
DEFAULT_BLOCK_MINUTES = 30

CHALLENGE_PAT = re.compile(
    r"Just a moment\.\.\.|cf-challenge|challenges\.cloudflare\.com|captcha|Access Blocked|Request blocked|The request could not be satisfied",
    re.I,
)


class SourceError(Exception):
    """Raised with a message meant to be read by the agent."""


class Blocked(SourceError):
    pass


class RobotsDisallowed(SourceError):
    pass


# ---------------------------------------------------------------- protección
import yaml  # noqa: E402

from proteger import Protegidas  # noqa: E402

ARBOLES = ROOT / "arboles"


class RutaProtegida(SourceError):
    pass


def config_arboles() -> dict[str, dict]:
    """config.local.yaml de cada árbol del registro, por nombre de árbol."""
    res = {}
    for p in sorted(ARBOLES.glob("*/config.local.yaml")):
        res[p.parent.name] = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return res


def rutas_protegidas(incluir_genhelper: bool = True) -> list[dict]:
    """Rutas de solo lectura declaradas por los árboles: export, documentos, GenHelper y extras."""
    vistas, res = set(), []
    for arbol, cfg in config_arboles().items():
        cand = [(cfg.get("export"), "export de Gramps"), (cfg.get("documentos"), "carpeta de documentos")]
        if incluir_genhelper:
            cand.append((cfg.get("genhelper"), "GenHelper"))
        cand += [(r, "protegida (extra)") for r in cfg.get("protegidas_extra") or []]
        for ruta, motivo in cand:
            if ruta and ruta not in vistas:
                vistas.add(ruta)
                res.append({"ruta": ruta, "motivo": motivo, "arbol": arbol})
    return res


PROTEGIDAS = Protegidas(r["ruta"] for r in rutas_protegidas())


# ---------------------------------------------------------------- alias de carpetas (privacidad)
# Los nombres de carpeta de la carpeta de documentos pueden llevar el nombre de una persona viva ("ARBOL DE
# FULANO DE TAL"). `alias_carpetas` en config.local.yaml (que no se sube) los sustituye por un alias neutro en todo
# lo que gr.py enseña y en lo que escribe en el registro; las órdenes aceptan el alias como entrada y lo traducen.
#   alias_carpetas:
#     "ARBOL GENEALÓGICO DE FULANO DE TAL": "[carpeta del dueño]"
def alias_carpetas() -> dict[str, str]:
    """{nombre real: alias} de todos los árboles. Un alias repetido con otro nombre real es un error."""
    res: dict[str, str] = {}
    for arbol, cfg in config_arboles().items():
        for real, alias in (cfg.get("alias_carpetas") or {}).items():
            real, alias = str(real).strip(), str(alias).strip()
            if not real or not alias:
                continue
            if alias in res.values() and res.get(real) != alias:
                raise SourceError(f"alias_carpetas ({arbol}): el alias «{alias}» ya se usa para otra carpeta; "
                                  "cada alias debe ser único")
            res[real] = alias
    return res


def _patrones_alias(inverso: bool = False) -> list[tuple[re.Pattern, str]]:
    pares = [(a, r) if inverso else (r, a) for r, a in alias_carpetas().items()]
    pares.sort(key=lambda p: -len(p[0]))          # primero los nombres más largos
    return [(re.compile(re.escape(origen), re.IGNORECASE), destino.replace("\\", "\\\\"))
            for origen, destino in pares]


def ocultar_rutas(obj, _pat=None):
    """Sustituye los nombres reales de carpeta por su alias en un texto, o en listas y diccionarios (también claves)."""
    pat = _patrones_alias() if _pat is None else _pat
    if not pat:
        return obj
    if isinstance(obj, str):
        for p, alias in pat:
            obj = p.sub(alias, obj)
        return obj
    if isinstance(obj, dict):
        return {ocultar_rutas(k, pat): ocultar_rutas(v, pat) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(ocultar_rutas(v, pat) for v in obj)
    return obj


def revelar_ruta(texto: str) -> str:
    """Traduce un alias a la carpeta real (para las rutas que llegan como argumento)."""
    for p, real in _patrones_alias(inverso=True):
        texto = p.sub(real, texto)
    return texto

# ---------------------------------------------------------------- calibración ciega
CALIBRACION = ROOT / "validacion" / "calibracion"


def calibracion_activa(arbol: str) -> dict | None:
    """Estado de la calibración ciega si `arbol` está oculto (estado 'activa'); si no, None."""
    import json
    p = CALIBRACION / arbol / "estado.json"
    if not p.exists():
        return None
    st = json.loads(p.read_text(encoding="utf-8"))
    return st if st.get("estado") == "activa" else None


def comprobar_no_oculto(arbol: str) -> None:
    """Mientras dura una calibración, el árbol de origen no se lee: se trabaja con <árbol>-cal."""
    st = calibracion_activa(arbol)
    if st:
        raise SourceError(f"CALIBRACIÓN EN CURSO: el árbol '{arbol}' está oculto. Trabaja con '{st['cal']}'. "
                          f"Solo `gr.py calibracion-revelar {arbol}` lo vuelve a abrir.")


def comprobar_escritura(path) -> Path:
    """Devuelve `path` si se puede escribir; si cae dentro de una ruta protegida, RutaProtegida."""
    ruta = PROTEGIDAS.contiene(path)
    if ruta:
        raise RutaProtegida(f"PROTEGIDA: no se escribe en {path}: está dentro de {ruta}, que es de solo lectura.")
    return Path(path)


# Eventos de auditoría que escriben, con la posición de los argumentos que son rutas de destino.
_EVENTOS_ESCRITURA = {
    "os.mkdir": (0,), "os.remove": (0,), "os.rmdir": (0,), "os.rename": (0, 1), "os.link": (0, 1),
    "os.symlink": (0, 1), "os.truncate": (0,), "os.chmod": (0,), "os.utime": (0,), "os.chown": (0,),
    "shutil.copyfile": (1,), "shutil.copymode": (1,), "shutil.copystat": (1,), "shutil.copytree": (1,),
    "shutil.move": (0, 1), "shutil.rmtree": (0,), "shutil.unpack_archive": (1,),
}
_FLAGS_ESCRITURA = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


def _auditoria(evento: str, args: tuple) -> None:
    if evento == "open":
        if len(args) < 3:
            return
        path, mode, flags = args[:3]
        escribe = (any(c in mode for c in "wax+") if isinstance(mode, str)
                   else bool((flags or 0) & _FLAGS_ESCRITURA))
        if not escribe:
            return
        destinos = [path]
    else:
        pos = _EVENTOS_ESCRITURA.get(evento)
        if pos is None:
            return
        destinos = [args[i] for i in pos if i < len(args)]
    for d in destinos:
        if d is None or isinstance(d, int):
            continue
        ruta = PROTEGIDAS.contiene(d)
        if ruta:
            raise RutaProtegida(f"PROTEGIDA: {evento} sobre {d} bloqueado: está dentro de {ruta}, de solo lectura.")


sys.addaudithook(_auditoria)


# ---------------------------------------------------------------- state
def _load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"last": {}, "blocked_until": {}}


def _save_state(st: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1), encoding="utf-8")
    tmp.replace(STATE)


def block_host(host: str, minutes: float, reason: str) -> None:
    st = _load_state()
    st.setdefault("blocked_until", {})[host] = {"until": time.time() + minutes * 60, "reason": reason}
    _save_state(st)


def check_not_blocked(host: str) -> None:
    st = _load_state()
    b = st.get("blocked_until", {}).get(host)
    if b and b["until"] > time.time():
        mins = (b["until"] - time.time()) / 60
        raise Blocked(
            f"BLOCKED: {host} is locally marked as blocking us ({b['reason']}). "
            f"Do not contact it for another {mins:.0f} min. Use another source or assisted mode meanwhile."
        )


def _throttle(host: str) -> None:
    st = _load_state()
    wait = MIN_INTERVAL.get(host, DEFAULT_INTERVAL) - (time.time() - st.get("last", {}).get(host, 0))
    if wait > 0:
        time.sleep(wait)
    st = _load_state()
    st.setdefault("last", {})[host] = time.time()
    _save_state(st)


# ---------------------------------------------------------------- robots
_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT
class Robots:
    """robots.txt según el RFC 9309 (urllib.robotparser no lo sigue: aplica la primera regla que coincide y no
    entiende los comodines, así que `Disallow: /*docroot/` no bloqueaba nada y `Disallow: /` antes de `Allow: /$`
    bloqueaba la portada).

    * Grupos: líneas User-agent seguidas; los grupos repetidos de un mismo agente se fusionan.
    * Agente: un grupo se aplica si su nombre (en minúsculas, sin versión) está contenido en el token; si ningún
      grupo específico se aplica, vale el de `*`; sin grupos, todo permitido.
    * Reglas: `*` = cualquier secuencia, `$` final = fin de la ruta; se comparan con la ruta y la consulta
      descodificadas. Gana la regla que coincide con el patrón más largo; a igual longitud, Allow.
      Un Disallow vacío no bloquea nada. /robots.txt siempre se permite."""

    def __init__(self, text: str):
        self.groups: list[tuple[list[str], list[tuple[bool, str]]]] = []
        agents: list[str] = []
        rules: list[tuple[bool, str]] = []
        cerrado = False  # el grupo ya tiene reglas: un User-agent nuevo abre otro grupo
        for raw in (text or "").splitlines():
            line = raw.split("#", 1)[0].strip()
            key, sep, val = line.partition(":")
            if not sep:
                continue
            key, val = key.strip().lower(), val.strip()
            if key == "user-agent":
                if cerrado:
                    self.groups.append((agents, rules))
                    agents, rules, cerrado = [], [], False
                agents.append(val.split("/")[0].strip().lower())
            elif key == "sitemap" or not agents:
                continue
            else:
                cerrado = True
                if key in ("allow", "disallow") and val:
                    rules.append((key == "allow", val))
        if agents:
            self.groups.append((agents, rules))

    def _specific(self, token: str) -> list[list[tuple[bool, str]]]:
        t = token.lower()
        return [r for ags, r in self.groups if any(a and a != "*" and a in t for a in ags)]

    def has_specific_group(self, token: str) -> bool:
        return bool(self._specific(token))

    def rules_for(self, token: str) -> list[tuple[bool, str]]:
        grupos = self._specific(token) or [r for ags, r in self.groups if "*" in ags]
        return [regla for g in grupos for regla in g]

    @staticmethod
    def _coincide(patron: str, ruta: str) -> bool:
        anclado = patron.endswith("$")
        if anclado:
            patron = patron[:-1]
        rx = ".*".join(re.escape(p) for p in patron.split("*")) + ("$" if anclado else "")
        return re.match(rx, ruta, re.S) is not None

    def can_fetch(self, token: str, url: str) -> bool:
        u = urlparse(url)
        ruta = unquote(u.path or "/") + ("?" + unquote(u.query) if u.query else "")
        if ruta == "/robots.txt":
            return True
        mejor: tuple[int, bool] | None = None
        for allow, patron in self.rules_for(token):
            p = unquote(patron)
            if self._coincide(p, ruta) and (mejor is None or (len(p), allow) > mejor):
                mejor = (len(p), allow)
        return True if mejor is None else mejor[1]


_robots_mem: dict[str, Robots] = {}


def _robots_for(scheme: str, host: str) -> Robots:
    if host in _robots_mem:
        return _robots_mem[host]
    path = CACHE / "robots" / f"{host}.txt"
    text = None
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        try:
            _throttle(host)
            r = _session.get(f"{scheme}://{host}/robots.txt", timeout=30)
            text = r.text if r.status_code == 200 and "user-agent" in r.text.lower() else ""
        except requests.RequestException:
            text = ""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    rp = Robots(text)
    _robots_mem[host] = rp
    return rp


def _has_specific_group(rp: Robots, token: str) -> bool:
    return rp.has_specific_group(token)


def check_robots(url: str) -> None:
    """Claude/Anthropic-specific exclusions are always honoured. Generic ('*') rules are honoured too,
    except on hosts whose operator documents the endpoint for programmatic use (DOCUMENTED_APIS):
    there robots.txt targets crawlers, and the API's own usage policy governs (see sources-catalog.md)."""
    u = urlparse(url)
    rp = _robots_for(u.scheme, u.netloc)
    if u.netloc in DOCUMENTED_APIS:
        tokens = [t for t in ROBOTS_TOKENS if t != "*" and _has_specific_group(rp, t)]
    else:
        tokens = ROBOTS_TOKENS
    for tok in tokens:
        if not rp.can_fetch(tok, url):
            raise RobotsDisallowed(
                f"ROBOTS: {u.netloc}/robots.txt disallows '{tok}' for this path. "
                "Do not fetch it automatically: put it in the assisted-search list for the user."
            )


# ---------------------------------------------------------------- get
@dataclass
class Response:
    url: str
    status: int
    content_type: str
    content: bytes
    from_cache: bool

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.content)


def _cache_paths(url: str, headers: dict | None, data: dict | None = None):
    key = hashlib.sha256((url + json.dumps(headers or {}, sort_keys=True)
                          + (json.dumps(data, sort_keys=True) if data else "")).encode()).hexdigest()
    d = HTTP_CACHE / key[:2]
    return d / f"{key}.bin", d / f"{key}.json"


def get(url: str, *, headers: dict | None = None, cache_days: float = 30, robots: bool = True,
        expect_json: bool = False, timeout: float = 60, data: dict | None = None) -> Response:
    """GET (or POST when `data` is given: a public search form) under the access policy."""
    host = urlparse(url).netloc
    body_p, meta_p = _cache_paths(url, headers, data)
    if cache_days > 0 and meta_p.exists() and time.time() - meta_p.stat().st_mtime < cache_days * 86400:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        return Response(url, meta["status"], meta["content_type"], body_p.read_bytes(), True)

    check_not_blocked(host)
    if robots:
        check_robots(url)
    for attempt in range(3):
        _throttle(host)
        try:
            if data is not None:
                r = _session.post(url, data=data, headers=headers or {}, timeout=timeout)
            else:
                r = _session.get(url, headers=headers or {}, timeout=timeout)
        except requests.RequestException as e:
            if attempt == 2:
                raise SourceError(f"NETWORK: {url}: {e}")
            time.sleep(5 * (attempt + 1))
            continue
        ctype = r.headers.get("content-type", "")
        head = r.content[:4000].decode("utf-8", errors="replace")
        if r.status_code == 429:
            ra = r.headers.get("Retry-After")
            mins = (int(ra) / 60 if ra and ra.isdigit() else BLOCK_MINUTES.get(host, DEFAULT_BLOCK_MINUTES))
            block_host(host, max(mins, 1), f"HTTP 429 at {time.strftime('%H:%M')}")
            raise Blocked(f"BLOCKED: {host} answered 429 (rate limit). Marked blocked for {mins:.0f} min. Do not retry.")
        if r.status_code in (403, 503) and CHALLENGE_PAT.search(head) or (
            expect_json and "html" in ctype and CHALLENGE_PAT.search(head)
        ):
            mins = BLOCK_MINUTES.get(host, DEFAULT_BLOCK_MINUTES)
            block_host(host, mins, f"challenge/CAPTCHA page (HTTP {r.status_code}) at {time.strftime('%H:%M')}")
            raise Blocked(
                f"BLOCKED: {host} served a challenge/CAPTCHA or access-blocked page (HTTP {r.status_code}). "
                f"Marked blocked for {mins} min. Do NOT retry or try to get around it: on loc.gov each request "
                "during a block resets the countdown. Use another source or assisted mode."
            )
        if r.status_code >= 500 and attempt < 2:
            time.sleep(10 * (attempt + 1))
            continue
        if expect_json and "json" not in ctype:
            raise SourceError(f"UNEXPECTED: {url} returned {r.status_code} {ctype}, not JSON: {head[:200]!r}")
        if r.status_code == 200 and cache_days > 0:
            body_p.parent.mkdir(parents=True, exist_ok=True)
            body_p.write_bytes(r.content)
            meta_p.write_text(json.dumps({"url": url, "status": r.status_code, "content_type": ctype,
                                          "retrieved": time.strftime("%Y-%m-%d %H:%M:%S")}), encoding="utf-8")
        return Response(r.url, r.status_code, ctype, r.content, False)
    raise SourceError(f"FAILED: {url}")


def out(obj) -> None:
    """Print JSON for the agent, UTF-8 safe on Windows consoles. Folder names with an alias are shown aliased."""
    s = json.dumps(ocultar_rutas(obj), indent=1, ensure_ascii=False)
    sys.stdout.buffer.write(s.encode("utf-8") + b"\n")


def project_dir(slug: str) -> Path:
    p = ROOT / "projects" / slug
    if not p.is_dir():
        raise SourceError(f"No project '{slug}' at {p}. Create it with: gr.py new {slug} --title ...")
    return p
