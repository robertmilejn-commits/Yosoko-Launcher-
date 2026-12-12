import json, os, re, sys, shlex, uuid, hashlib, shutil, threading, subprocess, time, webbrowser
import urllib.request, urllib.parse, urllib.error, traceback, inspect, base64, zipfile, zlib
from pathlib import Path
import webview
import minecraft_launcher_lib as mll

APP = "Yosoko Launcher"
VERSION = "2.3"
ROOT = Path.home() / ".yosoko"
ROOT.mkdir(exist_ok=True)
CFG_FILE = ROOT / "config.json"
REDIRECT = "https://login.live.com/oauth20_desktop.srf"
UI = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "ui" / "index.html"
ELY_BASES = ["https://authserver.ely.by/auth", "https://authserver.ely.by/api/authlib-injector/authserver"]
ELY_API = "https://authserver.ely.by/api/authlib-injector"
KIND_DIRS = {"mod": "mods", "resourcepack": "resourcepacks", "shader": "shaderpacks", "world": "saves"}
CF_CLASS = {"mod": 6, "resourcepack": 12, "shader": 6552, "world": 17}
UA = {"User-Agent": "YosokoLauncher/2.3 (personal project)"}

DEFAULT = {
    "account": {"type": "offline", "nick": "Player", "client_id": "", "ms_name": "", "ely_name": ""},
    "settings": {"ram": 4, "res": "854×480", "java": "", "jvm": "-XX:+UseG1GC", "close": False,
                 "console": False, "verify": True, "lang": "Русский", "snaps": False, "theme": "purple"},
    "profiles": [], "selected": "", "servers": [],
}


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT))
    try:
        data = json.loads(CFG_FILE.read_text(encoding="utf-8"))
        for k in ("account", "settings"):
            cfg[k].update(data.get(k, {}))
        for k in ("profiles", "selected", "servers", "ms", "ely", "friends"):
            if k in data:
                cfg[k] = data[k]
    except Exception:
        pass
    return cfg


def safe(name):
    return re.sub(r"[^\w\- ]", "_", name).strip() or "profile"


def offline_uuid(nick):
    return str(uuid.UUID(bytes=hashlib.md5(("OfflinePlayer:" + nick).encode()).digest(), version=3))


MASK = "[СКРЫТО]"


def scrub_text(text, secrets=()):
    for sct in secrets:
        if sct and len(sct) >= 6:
            text = text.replace(sct, MASK)
    text = re.sub(r"(--(?:accessToken|sessionToken|session|uuid|clientToken)\s+)(\S+)", lambda m: m.group(1) + MASK, text)
    text = re.sub(r"(?i)((?:access_?token|client_?token|session(?:_?id)?)[\"']?\s*[:=]\s*[\"']?)[\w\-.+/=]{8,}", lambda m: m.group(1) + MASK, text)
    text = re.sub(r"(?i)(token:)[\w\-.]{16,}", lambda m: m.group(1) + MASK, text)
    text = re.sub(r"eyJ[\w\-]{8,}\.[\w\-]{8,}\.[\w\-]{8,}", MASK, text)
    return text


def analyze_crash(text, rc, ram=None):
    if "UnsupportedClassVersionError" in text:
        m = re.search(r"class file version (\d+)\.\d+.*?up to (\d+)\.\d+", text, re.S)
        d = "Нужна Java %d, а сейчас используется Java %d." % (int(m.group(1)) - 44, int(m.group(2)) - 44) if m else ""
        return ("Неподходящая версия Java (проверьте выбранную версию Java для этой версии Minecraft)", d)
    if "OutOfMemoryError" in text:
        return ("Недостаточно выделенной оперативной памяти (RAM)",
                "Увеличь память в настройках или в «Редактировать» для этой сборки" + (" (сейчас %s ГБ)." % ram if ram else "."))
    if re.search(r"ModResolutionException|Missing or unsupported mandatory dependencies|Could not find required mod|Incompatible mods found|Some of your mods are incompatible|Mod resolution failed", text):
        d = ""
        m = re.search(r"Mod ID: '([^']+)', Requested by: '([^']+)'", text)
        if m:
            d = "Нужен мод «%s» (его требует «%s»)." % (m.group(1), m.group(2))
        else:
            m = re.search(r"Mod '([^']+)' \(([^)]+)\)[^\n]*?requires[^\n]*", text)
            if m:
                d = m.group(0)[:200]
            else:
                m = re.search(r"Could not find required mod:?\s*([^\n]+)", text)
                if m:
                    d = "Не найден мод: " + m.group(1).strip()[:120]
        return ("Не хватает обязательной библиотеки или конфликт модов", d)
    if re.search(r"MixinApplyError|MixinTransformerError|InvalidMixinException|Mixin apply failed", text):
        d = ""
        m = re.search(r"([\w\-.]+)\.mixins?\.json", text) or re.search(r"from mod ([\w\-.]+)", text)
        if m:
            d = "Вероятный мод: " + m.group(1)
        return ("Ошибка совместимости модов (Mixin)", d)
    if re.search(r"EXCEPTION_ACCESS_VIOLATION|Pixel format not accelerated|GLFW error", text):
        return ("Сбой графического драйвера или OpenGL", "Обнови драйвер видеокарты и запусти игру снова.")
    return ("Неизвестная ошибка (код выхода: %s). Подробности в логе ниже" % rc, "")


def total_ram_gb():
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(round(m.ullTotalPhys / 1024 ** 3))
    except Exception:
        return 0


class ElyError(Exception):
    pass


def kw(fn, **k):
    try:
        ok = set(inspect.signature(fn).parameters)
        return {a: b for a, b in k.items() if a in ok}
    except Exception:
        return k


def log_err(e):
    try:
        with open(ROOT / "launcher.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + traceback.format_exc() + "\n")
    except Exception:
        pass


def http_post_json(url, payload, headers=None):
    h = dict(UA)
    h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def sha1_of(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def http_json(url, headers=None):
    h = dict(UA)
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
        return json.load(r)


class Api:
    def __init__(self):
        self._cfg = load_cfg()
        self._cfg.setdefault("friends", {})
        self._win = None
        self._busy = False
        self._ms = None
        self._last = 0
        self._proc = None
        self._logbuf = []
        self._secrets = []
        self._killed = False
        self._cause = ""

    # ---- helpers (names with _ are not exposed to JS)
    def _js(self, code):
        try:
            self._win.evaluate_js(code)
        except Exception:
            pass

    def _write(self):
        CFG_FILE.write_text(json.dumps(self._cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    def _public(self):
        c = json.loads(json.dumps(self._cfg))
        c.pop("ms", None)
        c.pop("ely", None)
        c["friends"] = self._friends()
        return c

    def _versions(self, snaps):
        try:
            return [v["id"] for v in mll.utils.get_version_list() if snaps or v["type"] == "release"][:250]
        except Exception:
            return []

    def _profile(self, name):
        return next((p for p in self._cfg["profiles"] if p["name"] == name), None)

    def _gamedir(self, name):
        d = ROOT / "profiles" / safe(name)
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ---- API for JS
    def init(self):
        return {"cfg": self._public(), "versions": self._versions(self._cfg["settings"].get("snaps", False)), "root": str(ROOT), "sys": {"ram_gb": total_ram_gb()}}

    def save(self, cfg):
        for k in ("account", "settings", "profiles", "selected", "servers"):
            if k in cfg:
                if k == "profiles":
                    for p in cfg[k]:
                        old = self._profile(p.get("name"))
                        if old:
                            for f in ("last", "play"):
                                if old.get(f, 0) > p.get(f, 0):
                                    p[f] = old[f]
                self._cfg[k] = cfg[k]
        self._write()
        return True

    def versions(self, snaps):
        return self._versions(bool(snaps))

    def open_folder(self, name):
        try:
            os.startfile(str(self._gamedir(name)))
        except Exception:
            pass

    # ---- game process, logs, crash handling
    def _running(self):
        return bool(self._proc and self._proc.poll() is None)

    def kill(self):
        p = self._proc
        if p and p.poll() is None:
            self._killed = True
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
            return {"ok": True}
        return {"ok": False}

    def _pump(self, proc, prof, gdir, started, ram):
        buf, last = [], time.time()

        def flush():
            nonlocal buf, last
            if buf:
                self._js("onLog(%s)" % json.dumps(buf))
                buf = []
            last = time.time()

        try:
            for raw in proc.stdout:
                line = scrub_text(raw.rstrip("\r\n"), self._secrets)
                self._logbuf.append(line)
                if len(self._logbuf) > 8000:
                    del self._logbuf[:1000]
                buf.append(line)
                if len(buf) >= 60 or time.time() - last > 0.2:
                    flush()
        except Exception as e:
            log_err(e)
        flush()
        rc = proc.wait()
        prof["last"] = int(started)
        prof["play"] = int(prof.get("play", 0)) + int(time.time() - started)
        try:
            self._write()
        except Exception:
            pass
        self._js("onStats(%s,%d,%d)" % (json.dumps(prof["name"]), prof["last"], prof["play"]))
        self._js("onGameState(false)")
        if self._killed:
            self._js("onStatus('Игра остановлена')")
            return
        if rc != 0:
            self._handle_crash(prof, gdir, started, rc, ram)

    def _read_tail(self, path, n=400000):
        try:
            return Path(path).read_text(encoding="utf-8", errors="replace")[-n:]
        except Exception:
            return ""

    def _newest_crash(self, gdir, since=0):
        try:
            files = [f for f in (gdir / "crash-reports").glob("crash-*.txt") if f.stat().st_mtime >= since]
            if files:
                return self._read_tail(max(files, key=lambda f: f.stat().st_mtime), 300000)
        except Exception:
            pass
        return ""

    def _handle_crash(self, prof, gdir, started, rc, ram):
        crash = self._newest_crash(gdir, started - 2)
        latest = self._read_tail(gdir / "logs" / "latest.log")
        full = "\n".join([crash, latest, "\n".join(self._logbuf)])
        cause, detail = analyze_crash(full, rc, ram)
        self._cause = cause + (" " + detail if detail else "")
        self._js("onCrash(%s)" % json.dumps({"rc": rc, "cause": cause, "detail": detail, "has_crash": bool(crash)}))

    def log_get(self, kind, name):
        try:
            gdir = self._gamedir(name)
            if kind == "latest":
                text = self._read_tail(gdir / "logs" / "latest.log")
            elif kind == "crash":
                text = self._newest_crash(gdir)
            else:
                text = "\n".join(self._logbuf)
                if self._cause:
                    text = "=== Возможная причина вылета: %s ===\n\n%s" % (self._cause, text)
            return {"ok": True, "text": scrub_text(text, self._secrets)}
        except Exception as e:
            return {"ok": False, "text": "", "msg": str(e)}

    def log_save(self, kind, name):
        text = self.log_get(kind, name)["text"]
        fname = "yosoko-%s-%s.txt" % (kind, time.strftime("%Y%m%d-%H%M%S"))
        path, failed = None, False
        try:
            dlg = getattr(webview, "FileDialog", None)
            typ = dlg.SAVE if dlg else webview.SAVE_DIALOG
            res = self._win.create_file_dialog(typ, save_filename=fname)
            if res:
                path = res if isinstance(res, str) else res[0]
            else:
                return {"ok": False, "msg": "Сохранение отменено"}
        except Exception:
            failed = True
        try:
            if failed or not path:
                d = ROOT / "logs"
                d.mkdir(exist_ok=True)
                path = str(d / fname)
            Path(path).write_text(text, encoding="utf-8")
            return {"ok": True, "msg": "Сохранено: " + str(path)}
        except Exception as e:
            return {"ok": False, "msg": "Не удалось сохранить: " + str(e)[:80]}

    def profile_rename(self, old, new):
        new = (new or "").strip()
        p = self._profile(old)
        if not p or not new:
            return {"ok": False, "msg": "Некорректное имя"}
        if new != old and self._profile(new):
            return {"ok": False, "msg": "Сборка с таким именем уже есть"}
        src, dst = ROOT / "profiles" / safe(old), ROOT / "profiles" / safe(new)
        try:
            if src.exists() and safe(old) != safe(new):
                if dst.exists():
                    return {"ok": False, "msg": "Папка с таким именем уже существует"}
                src.rename(dst)
        except Exception as e:
            return {"ok": False, "msg": "Не удалось переименовать папку: " + str(e)[:80]}
        p["name"] = new
        if self._cfg.get("selected") == old:
            self._cfg["selected"] = new
        self._write()
        return {"ok": True}

    def profile_delete(self, name, files):
        p = self._profile(name)
        if not p:
            return {"ok": False}
        self._cfg["profiles"].remove(p)
        if self._cfg.get("selected") == name:
            self._cfg["selected"] = self._cfg["profiles"][0]["name"] if self._cfg["profiles"] else ""
        if files:
            d = ROOT / "profiles" / safe(name)
            base = (ROOT / "profiles").resolve()
            if d.exists() and str(d.resolve()).startswith(str(base)):
                shutil.rmtree(d, ignore_errors=True)
        self._write()
        return {"ok": True}

    def open_log(self, name):
        p = self._gamedir(name) / "game.log"
        if not p.exists():
            p = ROOT / "launcher.log"
        try:
            if not p.exists():
                p.write_text("Лог пока пуст.", encoding="utf-8")
            os.startfile(str(p))
        except Exception:
            pass

    # ---- skins
    def _ms_token(self):
        c = self._cfg
        ms = mll.microsoft_account.complete_refresh(c["account"]["client_id"], None, REDIRECT, c["ms"]["refresh_token"])
        c["ms"] = ms
        self._write()
        return ms["access_token"]

    def _upload_skin_ms(self, slim):
        boundary = "----yosoko" + uuid.uuid4().hex
        png = (ROOT / "skin.png").read_bytes()
        body = b"".join([
            ('--%s\r\nContent-Disposition: form-data; name="variant"\r\n\r\n%s\r\n' % (boundary, "slim" if slim else "classic")).encode(),
            ('--%s\r\nContent-Disposition: form-data; name="file"; filename="skin.png"\r\nContent-Type: image/png\r\n\r\n' % boundary).encode(),
            png, ("\r\n--%s--\r\n" % boundary).encode()])
        h = dict(UA)
        h.update({"Authorization": "Bearer " + self._ms_token(), "Content-Type": "multipart/form-data; boundary=" + boundary})
        urllib.request.urlopen(urllib.request.Request("https://api.minecraftservices.com/minecraft/profile/skins", data=body, method="POST", headers=h), timeout=40)

    def set_skin(self, data_url, slim):
        try:
            if data_url:
                (ROOT / "skin.png").write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
            elif not (ROOT / "skin.png").exists():
                return {"ok": True, "msg": ""}
            self._cfg["account"]["slim"] = bool(slim)
            self._write()
            if self._cfg["account"]["type"] == "microsoft" and self._cfg.get("ms"):
                self._upload_skin_ms(slim)
                return {"ok": True, "msg": "Скин отправлен в твой аккаунт Minecraft, его увидят все"}
            if self._cfg["account"]["type"] == "ely":
                return {"ok": True, "msg": "Скин сохранён здесь. Для Ely.by скин меняется на сайте ely.by"}
            return {"ok": True, "msg": "Скин сохранён. В игре появится при запуске сборки с Fabric или Forge"}
        except Exception as e:
            log_err(e)
            return {"ok": False, "msg": "Не удалось сохранить скин: " + str(e)[:80]}

    def clear_skin(self):
        try:
            (ROOT / "skin.png").unlink()
        except Exception:
            pass
        return {"ok": True}

    def get_skin(self):
        acc = self._cfg["account"]
        if acc["type"] == "ely" and acc.get("ely_name"):
            try:
                t = http_json("https://skinsystem.ely.by/textures/" + urllib.parse.quote(acc["ely_name"]))
                sk = t.get("SKIN")
                if sk:
                    raw = urllib.request.urlopen(urllib.request.Request(sk["url"], headers=UA), timeout=20).read()
                    return {"ok": True, "data": "data:image/png;base64," + base64.b64encode(raw).decode(),
                            "slim": (sk.get("metadata") or {}).get("model") == "slim"}
            except Exception as e:
                log_err(e)
        if acc["type"] == "microsoft" and self._cfg.get("ms"):
            try:
                req = urllib.request.Request("https://api.minecraftservices.com/minecraft/profile",
                                             headers=dict(UA, Authorization="Bearer " + self._ms_token()))
                prof = json.load(urllib.request.urlopen(req, timeout=20))
                sk = next((x for x in prof.get("skins", []) if x.get("state") == "ACTIVE"), None)
                if sk:
                    raw = urllib.request.urlopen(urllib.request.Request(sk["url"], headers=UA), timeout=20).read()
                    return {"ok": True, "data": "data:image/png;base64," + base64.b64encode(raw).decode(), "slim": sk.get("variant") == "SLIM"}
            except Exception as e:
                log_err(e)
        p = ROOT / "skin.png"
        if p.exists():
            return {"ok": True, "data": "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode(), "slim": bool(acc.get("slim"))}
        return {"ok": False}

    def _offline_skin(self, name, gdir, prof, status):
        if prof["loader"] == "Vanilla":
            status("Скин в игре: нужна сборка Fabric или Forge")
            return
        try:
            mdir = gdir / "mods"
            mdir.mkdir(exist_ok=True)
            if not any("customskinloader" in f.name.lower() for f in mdir.glob("*.jar")):
                status("Ставлю CustomSkinLoader...")
                self._install_mod("idMHQ4n2", prof["version"], prof["loader"], mdir, set(), 0)
            dst = gdir / "CustomSkinLoader" / "LocalSkin" / "skins"
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "skin.png", dst / (name + ".png"))
        except Exception as e:
            log_err(e)
            status("Скин не применён: " + str(e)[:40])

    # ---- CurseForge
    def _cf_headers(self):
        key = (self._cfg["settings"].get("cf_key") or "").strip().strip('"').strip("'").strip()
        if not key:
            raise Exception("Нужен API-ключ CurseForge: Настройки, блок «Лаунчер»")
        return {"x-api-key": key, "Accept": "application/json"}

    def _cf_get(self, url):
        h = self._cf_headers()
        h["Accept"] = "application/json"
        try:
            return http_json(url, h)
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "ignore")[:120]
            except Exception:
                pass
            raise Exception("HTTP %s %s" % (e.code, body.strip()))

    def cf_check(self):
        try:
            r = self._cf_get("https://api.curseforge.com/v1/games/432")
            return {"ok": True, "msg": "Ключ работает: " + r["data"]["name"]}
        except Exception as e:
            m = str(e)
            if "403" in m:
                hint = " Ключ не принят. Проверь, что скопировал его целиком (он начинается с $2a$) из console.curseforge.com. Если всё верно, попробуй включить VPN: доступ мог быть закрыт для твоего региона."
            elif "401" in m:
                hint = " Ключ неверный или не активирован."
            else:
                hint = ""
            return {"ok": False, "msg": m[:120] + "." + hint}

    def _cf_err(self, e):
        if isinstance(e, urllib.error.HTTPError):
            if e.code in (401, 403):
                return "CurseForge не принял ключ (ошибка %d). Скопируй ключ целиком с console.curseforge.com (раздел API Keys) и нажми «Проверить ключ» в настройках." % e.code
            return "CurseForge: ошибка %d" % e.code
        return "CurseForge: " + str(e)[:100]

    def cf_search(self, query, version, loader, kind="mod", sort="downloads"):
        try:
            h = self._cf_headers()
            params = {"gameId": 432, "classId": CF_CLASS.get(kind, 6), "searchFilter": query, "gameVersion": version,
                      "pageSize": 20, "sortField": {"downloads": 2, "newest": 11, "updated": 3}.get(sort, 2), "sortOrder": "desc"}
            lt = {"fabric": 4, "forge": 1}.get(loader.lower())
            if kind == "mod" and lt:
                params["modLoaderType"] = lt
            data = self._cf_get("https://api.curseforge.com/v1/mods/search?" + urllib.parse.urlencode(params))["data"]
            return {"ok": True, "items": [{"id": str(m["id"]), "title": m["name"], "desc": m.get("summary", ""),
                    "icon": (m.get("logo") or {}).get("thumbnailUrl", ""),
                    "author": (m.get("authors") or [{}])[0].get("name", ""), "downloads": int(m.get("downloadCount", 0)),
                    "url": (m.get("links") or {}).get("websiteUrl", "")} for m in data]}
        except Exception as e:
            return {"ok": False, "msg": self._cf_err(e)}

    def _extract_world(self, zpath, saves):
        with zipfile.ZipFile(zpath) as z:
            infos = [m for m in z.infolist() if not m.filename.startswith("__MACOSX")]
            tops = {m.filename.split("/")[0] for m in infos if m.filename.strip("/")}
            root = saves if len(tops) == 1 else saves / safe(Path(zpath).stem)
            root.mkdir(parents=True, exist_ok=True)
            base = root.resolve()
            for m in infos:
                out = (root / m.filename).resolve()
                if str(out).startswith(str(base)):
                    z.extract(m, root)

    def _cf_install(self, mid, version, loader, kind, dest, h, seen, depth):
        if mid in seen:
            return 0
        seen.add(mid)
        q = {"gameVersion": version, "pageSize": 10}
        lt = {"fabric": 4, "forge": 1}.get(loader.lower(), 0)
        if kind == "mod":
            q["modLoaderType"] = lt
        files = self._cf_get(f"https://api.curseforge.com/v1/mods/{mid}/files?" + urllib.parse.urlencode(q))["data"]
        if not files:
            raise Exception("Нет файла под эту версию")
        f = sorted(files, key=lambda x: x["fileDate"], reverse=True)[0]
        if not f.get("downloadUrl"):
            raise PermissionError("restricted")
        target = dest / f["fileName"]
        with urllib.request.urlopen(urllib.request.Request(f["downloadUrl"], headers=UA), timeout=90) as r, open(target, "wb") as out:
            shutil.copyfileobj(r, out)
        if kind == "world":
            self._extract_world(target, dest)
            target.unlink()
        n = 1
        if kind == "mod" and depth < 3:
            for d in f.get("dependencies", []):
                if d.get("relationType") == 3:
                    try:
                        n += self._cf_install(str(d["modId"]), version, loader, kind, dest, h, seen, depth + 1)
                    except Exception:
                        pass
        return n

    def cf_install(self, mid, profile_name, page_url, kind="mod"):
        p = self._profile(profile_name)
        if not p or (kind == "mod" and p["loader"] == "Vanilla"):
            return {"ok": False, "msg": "Для модов нужен профиль с Fabric или Forge"}
        try:
            h = self._cf_headers()
            dest = self._gamedir(p["name"]) / KIND_DIRS.get(kind, "mods")
            dest.mkdir(exist_ok=True)
            n = self._cf_install(mid, p["version"], p["loader"], kind, dest, h, set(), 0)
            hint = " Карта появится в списке миров игры." if kind == "world" else (" Для шейдеров нужен мод Iris." if kind == "shader" else "")
            return {"ok": True, "msg": f"Установлено: {n}." + hint}
        except PermissionError:
            if page_url:
                webbrowser.open(page_url)
            return {"ok": False, "msg": "Автор запретил скачивание из лаунчеров. Открыл страницу: скачай файл вручную в нужную папку через «Папка игры»"}
        except Exception as e:
            return {"ok": False, "msg": self._cf_err(e) if isinstance(e, urllib.error.HTTPError) else "Не удалось: " + str(e)[:120]}

    # ---- friends
    def _friends(self):
        out = []
        for n, f in self._cfg.get("friends", {}).items():
            m = f["m"]
            out.append({"name": n, "version": m["mc"], "loader": m["loader"], "mods": len(m.get("mods", [])),
                        "packs": len(m.get("res", [])) + len(m.get("shd", [])), "addr": m.get("addr", ""), "miss": len(m.get("miss", []))})
        return out

    def friend_code(self, profile_name, address):
        p = self._profile(profile_name)
        if not p:
            return {"ok": False, "msg": "Сборка не найдена"}
        try:
            gdir = self._gamedir(p["name"])
            m = {"v": 1, "mc": p["version"], "loader": p["loader"], "addr": (address or "").strip(),
                 "mods": [], "res": [], "shd": [], "miss": []}
            for key, dirname in (("mods", "mods"), ("res", "resourcepacks"), ("shd", "shaderpacks")):
                d = gdir / dirname
                files = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() in (".jar", ".zip")] if d.exists() else []
                if not files:
                    continue
                hs = {sha1_of(f): f for f in files}
                found = http_post_json("https://api.modrinth.com/v2/version_files", {"hashes": list(hs), "algorithm": "sha1"})
                for h, f in hs.items():
                    v = found.get(h)
                    if v:
                        m[key].append([v["project_id"], v["id"], h, f.name])
                    else:
                        m["miss"].append(f.name)
            raw = zlib.compress(json.dumps(m, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), 9)
            code = "YOSOKO1:" + base64.urlsafe_b64encode(raw).decode()
            msg = "Код готов: модов %d, ресурсов %d." % (len(m["mods"]), len(m["res"]) + len(m["shd"]))
            if m["miss"]:
                msg += " Не найдено на Modrinth: %d (друг не получит их автоматически)." % len(m["miss"])
            return {"ok": True, "code": code, "msg": msg}
        except Exception as e:
            log_err(e)
            return {"ok": False, "msg": "Не удалось: " + str(e)[:100]}

    def friend_add(self, name, code):
        try:
            code = (code or "").strip()
            if not name:
                return {"ok": False, "msg": "Введи имя друга"}
            if not code.startswith("YOSOKO1:"):
                return {"ok": False, "msg": "Это не код Yosoko"}
            data = zlib.decompressobj().decompress(base64.urlsafe_b64decode(code[8:]), 2000000)
            m = json.loads(data.decode("utf-8"))
            if m.get("v") != 1 or not m.get("mc") or m.get("loader") not in ("Vanilla", "Fabric", "Forge"):
                raise ValueError("неверный формат")
            self._cfg.setdefault("friends", {})[name] = {"m": m}
            self._write()
            return {"ok": True, "msg": "Друг добавлен: " + name, "friends": self._friends()}
        except Exception as e:
            return {"ok": False, "msg": "Код не подошёл: " + str(e)[:80]}

    def friend_remove(self, name):
        self._cfg.get("friends", {}).pop(name, None)
        self._write()
        return {"ok": True, "friends": self._friends()}

    def _sync_friend(self, prof, status):
        f = self._cfg.get("friends", {}).get(prof.get("friend", ""))
        if not f:
            return
        m = f["m"]
        gdir = self._gamedir(prof["name"])
        marker = gdir / ".yosoko_sync.json"
        try:
            old = json.loads(marker.read_text(encoding="utf-8"))
        except Exception:
            old = []
        keep = []
        for key, dirname in (("mods", "mods"), ("res", "resourcepacks"), ("shd", "shaderpacks")):
            items = m.get(key, [])
            if not items:
                continue
            d = gdir / dirname
            d.mkdir(exist_ok=True)
            hashes = [i[2] for i in items]
            found = http_post_json("https://api.modrinth.com/v2/version_files", {"hashes": hashes, "algorithm": "sha1"})
            for h in hashes:
                v = found.get(h)
                if not v:
                    continue
                fl = next((x for x in v["files"] if (x.get("hashes") or {}).get("sha1") == h), v["files"][0])
                name = os.path.basename(fl["filename"])
                if not name.lower().endswith((".jar", ".zip")):
                    continue
                target = d / name
                keep.append(dirname + "/" + name)
                if target.exists() and sha1_of(target) == h:
                    continue
                status("Скачиваю " + name[:30] + "...")
                with urllib.request.urlopen(urllib.request.Request(fl["url"], headers=UA), timeout=90) as rr, open(target, "wb") as out:
                    shutil.copyfileobj(rr, out)
                if sha1_of(target) != h:
                    target.unlink()
                    raise Exception("Файл " + name + " скачался повреждённым")
        for rel in old:
            if rel not in keep:
                try:
                    (gdir / rel).unlink()
                except Exception:
                    pass
        marker.write_text(json.dumps(keep), encoding="utf-8")

    # ---- Ely.by
    def _ely_post(self, path, payload):
        last = None
        for base in ELY_BASES:
            try:
                req = urllib.request.Request(base + path, data=json.dumps(payload).encode(), method="POST",
                                             headers=dict(UA, **{"Content-Type": "application/json"}))
                with urllib.request.urlopen(req, timeout=25) as r:
                    txt = r.read()
                return json.loads(txt) if txt else {}
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "ignore")
                try:
                    j = json.loads(body)
                except Exception:
                    j = {}
                if e.code == 404:
                    last = e
                    continue
                raise ElyError(j.get("errorMessage") or j.get("error") or ("HTTP %s" % e.code))
            except urllib.error.URLError as e:
                last = e
        raise ElyError("Нет связи с Ely.by: %s" % last)

    def ely_login(self, login, password, code):
        if not login or not password:
            return {"ok": False, "msg": "Введи логин и пароль Ely.by"}
        try:
            ely = self._cfg.get("ely") or {}
            client = ely.get("clientToken") or uuid.uuid4().hex
            pw = password + (":" + code.strip() if code and code.strip() else "")
            r = self._ely_post("/authenticate", {"username": login, "password": pw, "clientToken": client, "requestUser": False})
            prof = r["selectedProfile"]
            self._cfg["ely"] = {"accessToken": r["accessToken"], "clientToken": client, "id": prof["id"], "name": prof["name"]}
            self._cfg["account"].update(type="ely", ely_name=prof["name"])
            self._write()
            return {"ok": True, "name": prof["name"], "msg": "Вход выполнен: " + prof["name"]}
        except ElyError as e:
            m = str(e)
            if "two factor" in m.lower() or "двух" in m.lower():
                m = "Нужен код двухфакторной защиты: впиши его в поле «Код 2FA» и нажми «Войти» ещё раз"
            return {"ok": False, "msg": m[:140]}
        except Exception as e:
            log_err(e)
            return {"ok": False, "msg": "Ошибка: " + str(e)[:100]}

    def _ely_token(self):
        ely = self._cfg["ely"]
        try:
            self._ely_post("/validate", {"accessToken": ely["accessToken"]})
        except ElyError:
            r = self._ely_post("/refresh", {"accessToken": ely["accessToken"], "clientToken": ely["clientToken"]})
            ely["accessToken"] = r["accessToken"]
            if r.get("selectedProfile"):
                ely["id"], ely["name"] = r["selectedProfile"]["id"], r["selectedProfile"]["name"]
            self._write()
        return ely

    def _authlib(self, status):
        jar = ROOT / "authlib-injector.jar"
        if jar.exists():
            return str(jar)
        status("Скачиваю authlib-injector...")
        info = http_json("https://api.github.com/repos/yushijinhun/authlib-injector/releases/latest")
        asset = next(a for a in info["assets"] if a["name"].endswith(".jar"))
        with urllib.request.urlopen(urllib.request.Request(asset["browser_download_url"], headers=UA), timeout=60) as r, open(jar, "wb") as out:
            shutil.copyfileobj(r, out)
        return str(jar)

    def ms_url(self, client_id):
        if not client_id:
            return {"ok": False, "msg": "Сначала вставь Azure Client ID"}
        try:
            url, state, verifier = mll.microsoft_account.get_secure_login_data(client_id, REDIRECT)
            self._ms = (client_id, state, verifier)
            webbrowser.open(url)
            return {"ok": True, "msg": "Войди в браузере, потом скопируй адрес из строки браузера и вставь ниже."}
        except Exception as e:
            return {"ok": False, "msg": "Ошибка: " + str(e)}

    def ms_finish(self, link):
        if not self._ms:
            return {"ok": False, "msg": "Сначала нажми «Открыть вход Microsoft»"}
        try:
            cid, state, verifier = self._ms
            code = mll.microsoft_account.parse_auth_code_url(link, state)
            acc = mll.microsoft_account.complete_login(cid, None, REDIRECT, code, verifier)
            self._cfg["ms"] = acc
            self._cfg["account"].update(type="microsoft", ms_name=acc["name"], client_id=cid)
            self._write()
            return {"ok": True, "name": acc["name"], "msg": "Вход выполнен: " + acc["name"]}
        except Exception as e:
            return {"ok": False, "msg": "Ошибка входа: " + str(e)}

    def mods_search(self, query, version, loader, kind="mod", sort="downloads"):
        try:
            if kind == "world":
                return {"ok": False, "msg": "Карт на Modrinth нет. Переключи источник на CurseForge."}
            facets = [["project_type:" + kind], ["versions:" + version]]
            if kind == "mod":
                facets.append(["categories:" + loader.lower()])
            url = "https://api.modrinth.com/v2/search?" + urllib.parse.urlencode(
                {"query": query, "limit": 20, "facets": json.dumps(facets),
                 "index": sort if sort in ("downloads", "newest", "updated") else "relevance"})
            hits = http_json(url)["hits"]
            return {"ok": True, "items": [{"id": h["project_id"], "title": h["title"], "desc": h["description"], "icon": h.get("icon_url") or "", "author": h.get("author") or "", "downloads": h.get("downloads", 0)} for h in hits]}
        except Exception as e:
            return {"ok": False, "msg": "Нет связи с Modrinth: " + str(e)}

    def _install_mod(self, pid, version, loader, mdir, seen, depth, kind="mod"):
        if pid in seen:
            return 0
        seen.add(pid)
        params = {"game_versions": json.dumps([version])}
        if kind == "mod":
            params["loaders"] = json.dumps([loader.lower()])
        vs = http_json(f"https://api.modrinth.com/v2/project/{pid}/version?" + urllib.parse.urlencode(params))
        if not vs:
            raise Exception("Нет версии под этот профиль")
        v = vs[0]
        f = next((x for x in v["files"] if x.get("primary")), v["files"][0])
        target = mdir / f["filename"]
        req = urllib.request.Request(f["url"], headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r, open(target, "wb") as out:
            shutil.copyfileobj(r, out)
        n = 1
        if kind == "mod" and depth < 3:
            for d in v.get("dependencies", []):
                if d.get("dependency_type") == "required" and d.get("project_id"):
                    try:
                        n += self._install_mod(d["project_id"], version, loader, mdir, seen, depth + 1)
                    except Exception:
                        pass
        return n

    def mod_install(self, pid, profile_name, kind="mod"):
        p = self._profile(profile_name)
        if not p or (kind == "mod" and p["loader"] == "Vanilla"):
            return {"ok": False, "msg": "Для модов нужен профиль с Fabric или Forge"}
        try:
            mdir = self._gamedir(p["name"]) / KIND_DIRS.get(kind, "mods")
            mdir.mkdir(exist_ok=True)
            n = self._install_mod(pid, p["version"], p["loader"], mdir, set(), 0, kind)
            hint = " Для шейдеров нужен мод Iris." if kind == "shader" else ""
            return {"ok": True, "msg": f"Установлено файлов: {n}." + hint}
        except Exception as e:
            return {"ok": False, "msg": "Не удалось: " + str(e)}

    def play(self, name, server=None):
        if self._busy:
            return {"ok": False, "msg": "Уже идёт загрузка"}
        if self._running():
            return {"ok": False, "msg": "Игра уже запущена"}
        p = self._profile(name)
        if not p:
            return {"ok": False, "msg": "Профиль не найден"}
        if self._cfg["account"]["type"] == "microsoft" and not self._cfg.get("ms"):
            return {"ok": False, "msg": "Сначала войди через Microsoft в Настройках"}
        if self._cfg["account"]["type"] == "ely" and not self._cfg.get("ely"):
            return {"ok": False, "msg": "Сначала войди через Ely.by в Настройках"}
        self._busy = True
        self._logbuf, self._cause, self._killed, self._secrets = [], "", False, []
        threading.Thread(target=self._run, args=(p, server), daemon=True).start()
        return {"ok": True}

    def _run(self, prof, server):
        try:
            cfg, s = self._cfg, self._cfg["settings"]
            mc, loader = prof["version"], prof["loader"]
            state = {"max": 1}

            def status(t):
                self._js("onStatus(%s)" % json.dumps(t[:60]))

            def progress(v):
                if time.time() - self._last > 0.12:
                    self._last = time.time()
                    self._js("onProgress(%.3f)" % min(1, v / max(state["max"], 1)))

            cb = {"setStatus": status, "setProgress": progress, "setMax": lambda m: state.update(max=m or 1)}

            if cfg["account"]["type"] == "microsoft":
                status("Обновляю вход Microsoft...")
                ms = mll.microsoft_account.complete_refresh(cfg["account"]["client_id"], None, REDIRECT, cfg["ms"]["refresh_token"])
                cfg["ms"] = ms
                self._write()
                name, uid, token = ms["name"], ms["id"], ms["access_token"]
            elif cfg["account"]["type"] == "ely":
                status("Проверяю вход Ely.by...")
                ely = self._ely_token()
                name, uid, token = ely["name"], ely["id"], ely["accessToken"]
            else:
                name = cfg["account"]["nick"] or "Player"
                uid, token = offline_uuid(name), "0"

            if prof.get("friend"):
                status("Синхронизирую сборку с другом...")
                self._sync_friend(prof, status)
            status("Скачиваю игру...")
            mll.install.install_minecraft_version(mc, str(ROOT), callback=cb)

            exe = s.get("java") or None
            if not exe:
                try:
                    info = mll.runtime.get_version_runtime_information(mc, str(ROOT))
                    if info:
                        mll.runtime.install_jvm_runtime(info["name"], str(ROOT), callback=cb)
                        exe = mll.runtime.get_executable_path(info["name"], str(ROOT))
                except Exception:
                    exe = None

            vid = mc
            if loader == "Fabric":
                status("Ставлю Fabric...")
                mll.fabric.install_fabric(mc, str(ROOT), **kw(mll.fabric.install_fabric, callback=cb, java=exe))
                vid = f"fabric-loader-{mll.fabric.get_latest_loader_version()}-{mc}"
            elif loader == "Forge":
                fv = mll.forge.find_forge_version(mc)
                if not fv:
                    raise Exception("Для этой версии нет Forge")
                status("Ставлю Forge...")
                mll.forge.install_forge_version(fv, str(ROOT), **kw(mll.forge.install_forge_version, callback=cb, java=exe))
                vid = mll.forge.forge_to_installed_version(fv)

            gdir = self._gamedir(prof["name"])
            ram = int(prof.get("ram") or s.get("ram", 4))
            opts = {"username": name, "uuid": uid, "token": token, "gameDirectory": str(gdir),
                    "jvmArguments": [f"-Xmx{ram}G", f"-Xms{min(ram, 2)}G"] + shlex.split(s.get("jvm", "")),
                    "launcherName": APP, "launcherVersion": VERSION}
            if cfg["account"]["type"] == "ely":
                opts["jvmArguments"].insert(0, "-javaagent:%s=%s" % (self._authlib(status), ELY_API))
            if exe:
                opts["executablePath"] = exe
            nums = re.findall(r"\d+", s.get("res", ""))
            if len(nums) == 2:
                opts.update(customResolution=True, resolutionWidth=nums[0], resolutionHeight=nums[1])
            if server:
                host, _, port = server.partition(":")
                opts["server"] = host
                if port:
                    opts["port"] = port
            if cfg["account"]["type"] == "offline" and (ROOT / "skin.png").exists():
                self._offline_skin(name, gdir, prof, status)
            cmd = mll.command.get_minecraft_command(vid, str(ROOT), opts)
            flags = 0x08000000 if os.name == "nt" else 0
            acc = cfg["account"]["type"]
            self._secrets = [x for x in (token if token != "0" else "", uid if acc != "offline" else "",
                                         uid.replace("-", "") if acc != "offline" else "",
                                         (cfg.get("ely") or {}).get("clientToken", "")) if x]
            self._logbuf.append(scrub_text("$ " + " ".join(cmd), self._secrets))
            status("Запуск игры...")
            if s.get("close"):
                lf = open(gdir / "game.log", "w", encoding="utf-8", errors="replace")
                subprocess.Popen(cmd, cwd=str(gdir), stdout=lf, stderr=subprocess.STDOUT, creationflags=flags)
                self._js("onDone(true,'Игра запущена')")
                time.sleep(1.5)
                self._win.destroy()
            else:
                proc = subprocess.Popen(cmd, cwd=str(gdir), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                        bufsize=1, creationflags=flags)
                self._proc = proc
                self._js("onGameState(true)")
                self._js("onDone(true,'Игра запущена')")
                threading.Thread(target=self._pump, args=(proc, prof, gdir, time.time(), ram), daemon=True).start()
        except Exception as e:
            log_err(e)
            msg = "%s: %s" % (type(e).__name__, e)
            self._logbuf.append(scrub_text("[Yosoko] Ошибка запуска: " + msg + "\n" + traceback.format_exc(), self._secrets))
            self._cause = "Ошибка запуска: " + msg[:140]
            self._js("onDone(false,%s)" % json.dumps(("Ошибка: " + msg)[:160]))
            self._js("onCrash(%s)" % json.dumps({"rc": None, "cause": "Не удалось запустить игру", "detail": msg[:200], "has_crash": False}))
        finally:
            self._busy = False


def main():
    api = Api()
    win = webview.create_window(f"{APP} {VERSION}", str(UI), js_api=api, width=1240, height=780, min_size=(980, 640))
    api._win = win
    webview.start()


if __name__ == "__main__":
    main()
