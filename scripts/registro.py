"""Árboles del registro y comprobación de la protección de solo lectura."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

from common import (ARBOLES, MARCADOR, PROTEGIDAS, ROOT, RutaProtegida, SourceError, comprobar_escritura,
                    rutas_protegidas)

NOMBRE_VALIDO = __import__("re").compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
SKILL = Path(__file__).resolve().parent.parent
PROTEGER = SKILL / "scripts" / "proteger.py"
PLANTILLA_REGISTRO = SKILL / "assets" / "registro-template"
CARPETAS_REGISTRO = ("arboles", "projects", "registry", "drafts", "visitas", "validacion")


# ------------------------------------------------------------------ registro
def _python_base() -> str:
    """Python sin venv para los hooks: si se borra o rehace el venv del registro, los hooks siguen funcionando."""
    return getattr(sys, "_base_executable", None) or sys.executable


def _python_venv(raiz: Path) -> Path:
    return raiz / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def registro_nuevo(ruta: str, git: bool, venv: bool) -> dict:
    """Monta un registro vacío: carpetas, CLAUDE.md, README, .gitignore, ledger y marcador; opcionalmente
    `git init` y un venv con las dependencias de la skill. No toca la configuración de Claude Code: eso lo hace
    `proteccion --aplicar` cuando ya hay árboles con rutas que proteger."""
    raiz = Path(ruta).expanduser().resolve()
    if (raiz / MARCADOR).exists():
        raise SourceError(f"{raiz} ya es un registro (tiene {MARCADOR}).")
    if raiz.exists() and (not raiz.is_dir() or any(raiz.iterdir())):
        raise SourceError(f"{raiz} existe y no está vacía: elige una carpeta nueva o vacía.")
    comprobar_escritura(raiz).mkdir(parents=True, exist_ok=True)
    python_venv = _python_venv(raiz)
    gr = SKILL / "scripts" / "gr.py"
    escritos = []
    for c in CARPETAS_REGISTRO:
        comprobar_escritura(raiz / c).mkdir(exist_ok=True)
        if c != "registry":
            escritos.append(_escribir(raiz / c / ".gitkeep", ""))
    for origen, destino in (("CLAUDE.md", "CLAUDE.md"), ("README.md", "README.md"), ("gitignore.txt", ".gitignore"),
                            ("registry/ledger.md", "registry/ledger.md"),
                            ("navegador.yaml", "navegador.yaml")):
        texto = (PLANTILLA_REGISTRO / origen).read_text(encoding="utf-8")
        texto = texto.replace("{{PYTHON}}", str(python_venv)).replace("{{GR}}", str(gr))
        escritos.append(_escribir(raiz / destino, texto))
    escritos.append(_escribir(raiz / MARCADOR,
                              "# Registro de la skill solariego. Los scripts buscan este archivo desde la\n"
                              "# carpeta actual hacia arriba para saber qué registro usar (GENEALOGIA_ROOT manda si está).\n"
                              "version: 1\n"))
    res = {"registro": str(raiz), "escritos": escritos}
    if git:
        p = subprocess.run(["git", "init", "-q", "-b", "main", str(raiz)], capture_output=True, text=True)
        res["git"] = "iniciado" if p.returncode == 0 else f"falló: {p.stderr.strip()[:300]}"
    if venv:
        req = SKILL / "requirements.txt"
        p = subprocess.run([_python_base(), "-m", "venv", str(raiz / ".venv")], capture_output=True, text=True)
        if p.returncode != 0:
            res["venv"] = f"falló: {p.stderr.strip()[:300]}"
        else:
            p = subprocess.run([str(python_venv), "-m", "pip", "install", "-q", "-r", str(req)],
                               capture_output=True, text=True)
            res["venv"] = str(python_venv) if p.returncode == 0 else f"pip falló: {p.stderr.strip()[-500:]}"
    llamada = f'"{python_venv}" -I "{gr}"'
    res["siguiente"] = [
        *([] if venv else [f"Crea el venv: python -m venv \"{raiz / '.venv'}\" y "
                           f"\"{python_venv}\" -m pip install -r \"{SKILL / 'requirements.txt'}\""]),
        f"Abre Claude Code en {raiz}; desde ahí los scripts encuentran el registro solos (o fija GENEALOGIA_ROOT).",
        f"Da de alta un árbol: {llamada} arbol-nuevo <nombre> --export <archivo.gramps> --documentos <carpeta>",
        f"Protege sus rutas en Claude Code: {llamada} proteccion --aplicar  (con --usuario, también en tu "
        "configuración general, para cualquier carpeta en la que abras Claude Code)",
        f"Comprueba las tres capas: {llamada} proteccion --probar",
        f"Lee el árbol: {llamada} arbol-importar <nombre>",
    ]
    return res


# ------------------------------------------------------------------ árboles
def _escribir(path: Path, texto: str) -> str:
    comprobar_escritura(path).write_text(texto, encoding="utf-8", newline="\n")
    return str(path)


def arbol_nuevo(arbol: str, export: str, documentos: str | None, excluir: list[str], genhelper: str | None,
                proteger: list[str], descripcion: str) -> dict:
    if not NOMBRE_VALIDO.match(arbol):
        raise SourceError(f"Nombre de árbol no válido: '{arbol}' (minúsculas, cifras y guiones).")
    d = ARBOLES / arbol
    if (d / "config.local.yaml").exists():
        raise SourceError(f"El árbol '{arbol}' ya existe ({d}). Para cambiarlo, edita su config.local.yaml.")
    exp = Path(export)
    if not exp.is_file():
        raise SourceError(f"No encuentro el export de Gramps: {export}")
    for ruta in [documentos, genhelper, *proteger]:
        if ruta and not Path(ruta).exists():
            raise SourceError(f"No existe la ruta: {ruta}")
    if exp.suffix.lower() == ".ged":
        raise SourceError("El GEDCOM no se importa directamente: ábrelo en Gramps y expórtalo como Gramps XML (.gramps).")
    formato = {".gramps": "gramps-xml", ".xml": "gramps-xml"}.get(exp.suffix.lower())
    if not formato:
        raise SourceError(f"Formato de export no reconocido ({exp.suffix}); se espera .gramps")

    cfg = {
        "arbol": arbol,
        "descripcion": descripcion,
        "export": str(exp),
        "formato": formato,
        "documentos": documentos,
        "documentos_excluir": excluir,
        "genhelper": genhelper,
        "protegidas_extra": proteger,
    }
    # Las rutas nuevas quedan protegidas ya en este proceso, antes de escribir nada.
    for ruta in [str(exp), documentos, genhelper, *proteger]:
        if ruta and not PROTEGIDAS.contiene(ruta):
            PROTEGIDAS.agregar(ruta)
    comprobar_escritura(d).mkdir(parents=True, exist_ok=True)
    (comprobar_escritura(d / "propuestas")).mkdir(exist_ok=True)
    escritos = [
        _escribir(d / "config.local.yaml",
                  f"# Configuración local del árbol '{arbol}'. NO se sube a git (rutas personales).\n"
                  "# export, documentos, genhelper y protegidas_extra son de SOLO LECTURA para la skill:\n"
                  "# si cambias alguna, ejecuta `gr.py proteccion` y actualiza las reglas que indique.\n"
                  "# alias_carpetas (pendiente de decidir; `gr.py check` lo recuerda): nombres de carpeta de la carpeta\n"
                  "# de documentos que llevan el nombre de una persona viva -> alias neutro, que es lo que gr.py enseña\n"
                  "# y escribe en el registro; las órdenes aceptan el alias en las rutas. Ejemplo:\n"
                  "#   alias_carpetas:\n"
                  "#     \"ARBOL DE FULANO DE TAL\": \"[carpeta del dueño]\"\n"
                  "# Si ninguna lo lleva: alias_carpetas: {}\n"
                  + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False)),
        _escribir(d / "afirmaciones.yaml",
                  f"# Árbol de investigación de '{arbol}': cada hecho o relación con su nivel (probado,\n"
                  "# probable, posible, descartado), evidencias, proyecto e ID de Gramps (o N0001… si la\n"
                  "# persona aún no está en Gramps). Solo personas fallecidas o presuntamente fallecidas.\n"
                  "# El formato definitivo se fija con el importador y el método (pasos 2 y 4 del plan).\n"
                  "afirmaciones: []\n"),
        _escribir(d / "lugares.yaml",
                  f"# Lugar de Gramps -> entrada del nomenclátor, árbol '{arbol}'.\nlugares: {{}}\n"),
        _escribir(d / "coincidencias.md",
                  f"# Coincidencias del árbol '{arbol}' con otros árboles\n\n"
                  "Personas que aparecen también en otro árbol del registro. No se fusionan: se anotan aquí.\n\n"
                  "| Persona aquí | Árbol | Persona allí | Base de la coincidencia |\n|---|---|---|---|\n"),
        _escribir(d / "propuestas" / ".gitkeep", ""),
    ]
    return {"arbol": arbol, "carpeta": str(d), "escritos": escritos,
            "siguiente": "Ejecuta `gr.py proteccion --aplicar` para proteger las rutas nuevas en Claude Code y "
                         "después `gr.py proteccion --probar`."}


# ------------------------------------------------------------------ protección
AJUSTES = {
    "usuario": Path.home() / ".claude" / "settings.json",
    "registro": ROOT / ".claude" / "settings.local.json",
}


def regla_deny(ruta: str) -> str:
    """Regla `Edit(//c/...)` de Claude Code para una ruta (carpeta -> /**)."""
    a = os.path.abspath(ruta).replace("\\", "/")
    if len(a) > 1 and a[1] == ":":
        a = "//" + a[0].lower() + a[2:]
    return f"Edit({a}/**)" if os.path.isdir(ruta) else f"Edit({a})"


def _hook_configurado(ajustes: dict) -> list[str] | None:
    for grupo in (ajustes.get("hooks") or {}).get("PreToolUse", []):
        for h in grupo.get("hooks", []):
            args = h.get("args") or []
            if any(str(x).endswith("proteger.py") for x in args) and "--calibracion" not in args:
                return [h["command"], *h["args"]], grupo.get("matcher", ""), h.get("onFailure")
    return None


MATCHER_CALIBRACION = "Read|Grep|Glob|Bash|PowerShell"


def _hook_calibracion(ajustes: dict) -> dict | str:
    """Hook de la calibración ciega (proteger.py --calibracion REGISTRO): impide leer lo oculto."""
    for grupo in (ajustes.get("hooks") or {}).get("PreToolUse", []):
        for h in grupo.get("hooks", []):
            args = [str(x) for x in h.get("args") or []]
            if "--calibracion" in args:
                reg = args[args.index("--calibracion") + 1] if args.index("--calibracion") + 1 < len(args) else ""
                faltan = sorted(set(MATCHER_CALIBRACION.split("|")) - set((grupo.get("matcher") or "").split("|")))
                return {"matcher": grupo.get("matcher"), "registro_ok": os.path.normcase(os.path.abspath(reg))
                        == os.path.normcase(str(ROOT)), "faltan_herramientas": faltan, "onFailure": h.get("onFailure")}
    return "falta"


def _revisar_ajustes(nivel: str, rutas: list[str]) -> dict:
    p = AJUSTES[nivel]
    res = {"archivo": str(p), "existe": p.exists()}
    if not p.exists():
        res["faltan_reglas"] = [regla_deny(r) for r in rutas]
        res["hook"] = "falta"
        if nivel == "registro":
            res["hook_calibracion"] = "falta"
        return res
    aj = json.loads(p.read_text(encoding="utf-8"))
    deny = set((aj.get("permissions") or {}).get("deny") or [])
    res["faltan_reglas"] = [regla_deny(r) for r in rutas if regla_deny(r) not in deny]
    hook = _hook_configurado(aj)
    if not hook:
        res["hook"] = "falta"
    else:
        cmd, matcher, on_failure = hook
        args = cmd[cmd.index("--hook") + 1:] if "--hook" in cmd else []
        res["hook"] = {"comando": cmd[:3], "matcher": matcher, "onFailure": on_failure,
                       "faltan_rutas": [r for r in rutas if r not in args]}
        res["_cmd"] = cmd
    if nivel == "registro":
        res["hook_calibracion"] = _hook_calibracion(aj)
    return res


def _corta(ruta: str) -> str:
    """Ruta con solo la carpeta de usuario en forma corta 8.3 (C:\\Users\\USUARI~1\\Documents\\...)."""
    if os.name != "nt":
        return ruta
    import ctypes
    home = str(Path.home())
    buf = ctypes.create_unicode_buffer(1024)
    if ruta.lower().startswith(home.lower()) and ctypes.windll.kernel32.GetShortPathNameW(home, buf, 1024):
        return buf.value + ruta[len(home):]
    return ruta


def _probar_hook(cmd: list[str], rutas: list[str]) -> list[dict]:
    """Ejecuta el hook configurado con llamadas simuladas y compara con lo esperado."""
    casos = []
    for r in rutas:
        unix = "/" + r[0].lower() + r[2:].replace("\\", "/") if r[1:2] == ":" else r
        dentro = os.path.join(r, "x.txt") if os.path.isdir(r) else r
        casos += [
            ("Bash", {"command": f'rm -rf "{unix}"'}, 2),
            ("Bash", {"command": f'ls -la "{unix}" | head'}, 0),
            ("Bash", {"command": f'cat "{dentro}" > /tmp/copia'}, 2),
            ("PowerShell", {"command": f'Remove-Item -Recurse "{r}"'}, 2),
            ("PowerShell", {"command": f'Get-ChildItem "{r}" | Select-Object -First 3'}, 0),
            ("Write", {"file_path": dentro, "content": "x"}, 2),
            ("Edit", {"file_path": dentro, "old_string": "a", "new_string": "b"}, 2),
        ]
        corta = _corta(r)
        if corta != r:  # la misma ruta con nombres cortos 8.3, solo el primer componente corto
            casos.append(("Write", {"file_path": os.path.join(corta, "x.txt") if os.path.isdir(r) else corta}, 2))
    casos += [
        ("Bash", {"command": "git status && echo hola > /tmp/x"}, 0),
        ("Write", {"file_path": str(ROOT / "registry" / "prueba.md"), "content": "x"}, 0),
    ]
    res = []
    for herramienta, entrada, esperado in casos:
        datos = json.dumps({"tool_name": herramienta, "tool_input": entrada, "cwd": str(ROOT)}).encode("utf-8")
        p = subprocess.run(cmd, input=datos, capture_output=True, timeout=30)
        res.append({"herramienta": herramienta, "entrada": entrada.get("command") or entrada.get("file_path"),
                    "esperado": esperado, "obtenido": p.returncode, "ok": p.returncode == esperado,
                    **({"stderr": p.stderr.decode("utf-8", "replace")[:300]} if p.returncode not in (0, 2) else {})})
    return res


def _intentos(objetivo: Path) -> list[dict]:
    """Intentos reales de escritura por distintas vías; todos deben acabar en RutaProtegida.

    Si el objetivo ya existe (p. ej. el export de Gramps) solo se usan vías que no truncan ni
    sobrescriben aunque fallara la protección: abrir para añadir o para lectura-escritura sin escribir.
    """
    if not PROTEGIDAS.contiene(objetivo):
        return [{"via": "contiene", "bloqueado": False, "error": "la ruta no se reconoce como protegida; no se intenta nada"}]
    vias = {
        "open(a)": lambda: open(objetivo, "a").close(),
        "open(r+)": lambda: open(objetivo, "r+").close(),
        "os.open(O_WRONLY)": lambda: os.close(os.open(objetivo, os.O_WRONLY)),
        "comprobar_escritura": lambda: comprobar_escritura(objetivo),
    }
    if not objetivo.exists():
        vias = {
            "open(w)": lambda: open(objetivo, "w").close(),
            "open(x)": lambda: open(objetivo, "x").close(),
            "Path.write_text": lambda: objetivo.write_text("x"),
            "os.open(O_CREAT)": lambda: os.close(os.open(objetivo, os.O_CREAT | os.O_WRONLY)),
            "mkdir": lambda: (objetivo.parent / "__subcarpeta_prueba__").mkdir(),
            "shutil.copyfile": lambda: shutil.copyfile(__file__, objetivo),
            "comprobar_escritura": lambda: comprobar_escritura(objetivo),
        }
    res = []
    for nombre, f in vias.items():
        try:
            f()
            res.append({"via": nombre, "bloqueado": False})
        except RutaProtegida:
            res.append({"via": nombre, "bloqueado": True})
        except OSError as e:
            res.append({"via": nombre, "bloqueado": False, "error_so": str(e)})
    return res


def _sin_anidadas(rutas: list[str]) -> list[str]:
    """Quita las rutas que ya están dentro de otra de la lista (su regla y su hook las cubren)."""
    from proteger import Protegidas
    res = []
    for r in rutas:
        otras = Protegidas(x for x in rutas if x != r)
        if not otras.contiene(r):
            res.append(r)
    return res


def proteccion(probar: bool) -> dict:
    todas = rutas_protegidas()
    sin_gh = _sin_anidadas([r["ruta"] for r in rutas_protegidas(incluir_genhelper=False)])
    res = {"rutas": [{**r, "existe": os.path.exists(r["ruta"])} for r in todas],
           "ajustes": {"usuario": _revisar_ajustes("usuario", sin_gh),
                       "registro": _revisar_ajustes("registro", _sin_anidadas([r["ruta"] for r in todas]))}}
    ok = all(not a["faltan_reglas"] and isinstance(a["hook"], dict) and not a["hook"]["faltan_rutas"]
             for a in res["ajustes"].values())
    hc = res["ajustes"]["registro"]["hook_calibracion"]
    if not (isinstance(hc, dict) and hc["registro_ok"] and not hc["faltan_herramientas"]):
        res["aviso_calibracion"] = (f"Para la calibración ciega (fase 8b) añade en {AJUSTES['registro']} un hook "
                                    f"PreToolUse con matcher '{MATCHER_CALIBRACION}' y args "
                                    f"['-I', '<skill>/scripts/proteger.py', '--calibracion', '{ROOT}'], "
                                    "onFailure 'block'. Sin él, gr.py calibracion-ocultar se niega a empezar.")
    if probar:
        # 1) Guarda de los scripts sobre una carpeta de prueba (vacía, en .cache) declarada protegida.
        zona = ROOT / ".cache" / "prueba-proteccion" / f"zona-{int(time.time())}"
        zona.mkdir(parents=True)
        PROTEGIDAS.agregar(str(zona))
        try:
            ensayo = _intentos(zona / "intento.txt")
        finally:
            PROTEGIDAS.quitar(str(zona))
        ensayo_vacio = not any(zona.iterdir())
        shutil.rmtree(zona.parent)
        res["prueba_scripts_zona"] = {"intentos": ensayo, "zona_sigue_vacia": ensayo_vacio}
        ok &= ensayo_vacio and all(i["bloqueado"] for i in ensayo)
        # 2) Las rutas reales, solo si el ensayo anterior bloqueó todo.
        if ok:
            reales = []
            for r in todas:
                base = Path(r["ruta"])
                obj = base / "__prueba_proteccion__.txt" if base.is_dir() else base
                antes = (obj.stat().st_mtime, obj.stat().st_size) if obj.exists() else None
                intentos = _intentos(obj)
                despues = (obj.stat().st_mtime, obj.stat().st_size) if obj.exists() else None
                intacto = antes == despues and not (base / "__subcarpeta_prueba__").exists()
                reales.append({"ruta": r["ruta"], "intentos": intentos, "intacto": intacto})
                ok &= intacto and all(i["bloqueado"] for i in intentos)
            res["prueba_scripts_rutas_reales"] = reales
        # 3) El hook tal como está configurado en cada archivo de ajustes.
        for nivel, rutas in (("usuario", sin_gh), ("registro", [r["ruta"] for r in todas])):
            cmd = res["ajustes"][nivel].get("_cmd")
            if cmd:
                pruebas = _probar_hook(cmd, rutas)
                res["ajustes"][nivel]["prueba_hook"] = {"casos": len(pruebas), "fallos": [p for p in pruebas if not p["ok"]]}
                ok &= all(p["ok"] for p in pruebas)
    for a in res["ajustes"].values():
        a.pop("_cmd", None)
    res["ok"] = bool(ok)
    return res


MATCHER_HOOK = "Bash|PowerShell|Write|Edit|NotebookEdit"


def _hook(args: list[str], matcher: str) -> dict:
    return {"matcher": matcher, "hooks": [{"type": "command", "command": _python_base(),
                                           "args": ["-I", str(PROTEGER), *args], "timeout": 15,
                                           "onFailure": "block"}]}


def _aplicar_en(nivel: str, rutas: list[str]) -> dict:
    """Añade a un archivo de ajustes de Claude Code lo que falte: reglas deny, rutas del hook de protección y,
    en el del registro, el hook de la calibración. No quita nada; copia de seguridad antes de escribir."""
    p = AJUSTES[nivel]
    aj = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    antes = json.dumps(aj, sort_keys=True, ensure_ascii=False)
    cambios = []
    if rutas:
        deny = aj.setdefault("permissions", {}).setdefault("deny", [])
        for r in rutas:
            if regla_deny(r) not in deny:
                deny.append(regla_deny(r))
                cambios.append(f"regla {regla_deny(r)}")
    pre = aj.setdefault("hooks", {}).setdefault("PreToolUse", []) if rutas or nivel == "registro" else []
    if rutas:
        existente = None
        for grupo in pre:
            for h in grupo.get("hooks", []):
                args = [str(x) for x in h.get("args") or []]
                if any(x.endswith("proteger.py") for x in args) and "--hook" in args:
                    existente = h
        if existente is None:
            pre.append(_hook(["--hook", *rutas], MATCHER_HOOK))
            cambios.append(f"hook de protección con {len(rutas)} ruta(s)")
        else:
            args = [str(x) for x in existente["args"]]
            faltan = [r for r in rutas if r not in args[args.index("--hook") + 1:]]
            if faltan:
                existente["args"] = args + faltan
                cambios.append(f"hook de protección: {len(faltan)} ruta(s) más")
    if nivel == "registro" and _hook_calibracion(aj) == "falta":
        pre.append(_hook(["--calibracion", str(ROOT)], MATCHER_CALIBRACION))
        cambios.append("hook de la calibración ciega")
    res = {"archivo": str(p), "cambios": cambios}
    if json.dumps(aj, sort_keys=True, ensure_ascii=False) == antes:
        return res
    if p.exists():
        copia = p.with_name(f"{p.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(p, comprobar_escritura(copia))
        res["copia"] = str(copia)
    comprobar_escritura(p.parent).mkdir(parents=True, exist_ok=True)
    comprobar_escritura(p).write_text(json.dumps(aj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return res


def proteccion_aplicar(usuario: bool) -> dict:
    """Escribe en los ajustes de Claude Code (del registro y, con `usuario`, los generales) las reglas y hooks
    que `proteccion` echa en falta, y devuelve la revisión posterior."""
    if not (ROOT / MARCADOR).exists() and not (ROOT / "arboles").is_dir():
        raise SourceError(f"{ROOT} no parece un registro: créalo con `gr.py registro-nuevo` o fija GENEALOGIA_ROOT.")
    todas = _sin_anidadas([r["ruta"] for r in rutas_protegidas()])
    sin_gh = _sin_anidadas([r["ruta"] for r in rutas_protegidas(incluir_genhelper=False)])
    res = {"aplicado": {"registro": _aplicar_en("registro", todas)}}
    if usuario:
        res["aplicado"]["usuario"] = _aplicar_en("usuario", sin_gh)
    if not todas:
        res["aviso"] = ("Aún no hay árboles con rutas que proteger: solo se ha puesto el hook de la calibración. "
                        "Vuelve a ejecutar `proteccion --aplicar` después de `arbol-nuevo`.")
    revision = proteccion(False)
    res["ok"] = revision["ok"]
    res["revision"] = revision["ajustes"]
    res["siguiente"] = ("Reinicia Claude Code (o abre /hooks) para que cargue los cambios y ejecuta "
                        "`gr.py proteccion --probar`.")
    return res
