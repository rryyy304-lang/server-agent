#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
# 🖥 Cyber Attack AI — کانکتور ایجنت لینوکسی
# روی سرور اجرا کن؛ به‌صورت outbound به سرویس وصل می‌شود (بدون پورت باز)
# فقط کتابخانه‌های استاندارد پایتون ۳ — بدون نیاز به نصب چیزی
#
# اجرا:
#   python3 cyber-agent.py --server https://YOUR-SITE --machine ID --token TOKEN
# ============================================================
import argparse, json, subprocess, sys, time, platform, os, socket, urllib.request, urllib.parse, urllib.error
import threading, collections

G = '\033[92m'; Y = '\033[93m'; R = '\033[91m'; C = '\033[96m'; B = '\033[1m'; N = '\033[0m'

def log(tag, msg, color=N):
    print(f"{color}[{time.strftime('%H:%M:%S')}] [{tag}]{N} {msg}", flush=True)

def sysinfo():
    try:
        info = {
            'host': socket.gethostname(),
            'os': platform.platform()[:80],
            'kernel': platform.release(),
            'user': os.environ.get('USER') or os.environ.get('LOGNAME') or '?',
            'arch': platform.machine(),
        }
        try:
            with open('/proc/uptime') as f:
                up = int(float(f.read().split()[0]) // 3600)
                info['uptime_h'] = up
        except Exception:
            pass
        return info
    except Exception:
        return {'host': '?'}

def http(method, url, data=None, timeout=15):
    req = urllib.request.Request(url, method=method)
    body = None
    if data is not None:
        body = json.dumps(data).encode('utf-8')
        req.add_header('Content-Type', 'application/json')
    req.add_header('User-Agent', 'CyberAttackAgent/1.0')
    try:
        with urllib.request.urlopen(req, data=body, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as he:
        if he.code == 429:
            return {'ok': False, '_http': 429}  # اتمام سهمیه‌ی روزانه — بک‌آف سخت
        raise

def run_cmd(cmd, timeout=600):  # 🐺 دست باز: اسکن‌های سنگین (sqlmap/nuclei) تا ۱۰ دقیقه فرصت دارند
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=timeout, errors='replace')  # stdin بسته — هیچ دستوری بلاک نمی‌شود
        return p.returncode, p.stdout[-45000:], p.stderr[-8000:]
    except subprocess.TimeoutExpired:
        return 124, '', f'⏱ دستور بعد از {timeout} ثانیه قطع شد (timeout)'
    except Exception as e:
        return 1, '', f'خطای اجرا: {e}'

PENDING = collections.deque()  # دستورهایی که ترد هارت‌بیت موقع مشغول‌بودن حلقه‌ی اصلی گرفته — گم نمی‌شوند
BUSY = threading.Event()       # وقتی حلقه‌ی اصلی دارد دستور طولانی اجرا می‌کند

def heartbeat(server, args):
    while True:
        try:
            if BUSY.is_set():
                q = urllib.parse.urlencode({'m': args.machine, 't': args.token, 'info': json.dumps(sysinfo())})
                d = http('GET', f"{server}/api/fleet/pull?{q}", timeout=15)
                if isinstance(d, dict) and d.get('ok'):
                    for c in d.get('cmds', []):
                        PENDING.append(c)  # تحویل گرفته ولی گم نمی‌شود — حلقه‌ی اصلی بعداً اجراش می‌کند
        except Exception:
            pass
        time.sleep(40)  # آستانه‌ی آفلاین ۹۰ ثانیه است — هر ۴۰ ثانیه تپش کافی است

def main():
    ap = argparse.ArgumentParser(description='Cyber Attack AI — کانکتور ایجنت لینوکسی')
    ap.add_argument('--server', required=True, help='آدرس سرویس مثل https://example.pages.dev')
    ap.add_argument('--machine', required=True, help='شناسه‌ی ماشین')
    ap.add_argument('--token', required=True, help='توکن ماشین')
    ap.add_argument('--interval', type=float, default=2.0, help='فاصله‌ی نظرسنجی هنگام فعالیت (ثانیه)')
    args = ap.parse_args()
    server = args.server.rstrip('/')

    print(f"""{C}{B}
   ██████╗██╗   ██╗██████╗ ███████╗██████╗      █████╗ ████████╗████████╗ █████╗  ██████╗██╗  ██╗
  ██╔════╝╚██╗ ██╔╝██╔══██╗██╔════╝██╔══██╗    ██╔══██╗╚══██╔══╝╚══██╔══╝██╔══██╗██╔════╝██║ ██╔╝
  ██║      ╚████╔╝ ██████╔╝█████╗  ██████╔╝    ███████║   ██║      ██║   ███████║██║     █████╔╝
  ██║       ╚██╔╝  ██╔══██╗██╔══╝  ██╔══██╗    ██╔══██║   ██║      ██║   ██╔══██║██║     ██╔═██╗
  ╚██████╗   ██║   ██████╔╝███████╗██║  ██║    ██║  ██║   ██║      ██║   ██║  ██║╚██████╗██║  ██╗
   ╚═════╝   ╚═╝   ╚═════╝ ╚══════╝╚═╝  ╚═╝    ╚═╝  ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝
{N}  🤖 کانکتور ایجنت — ماشین: {B}{args.machine}{N} → {server}
  ℹ  فقط اتصال خروجی HTTPS برقرار می‌شود؛ هیچ پورت ورودی لازم نیست.
  ⛔ توقف با Ctrl+C
""", flush=True)

    threading.Thread(target=heartbeat, args=(server, args), daemon=True).start()  # 💓 تپش حین اجرای طولانی
    fails = 0
    idle = 0
    while True:
        try:
            if PENDING:
                d = {'ok': True, 'cmds': []}
                while PENDING: d['cmds'].append(PENDING.popleft())
            else:
                q = urllib.parse.urlencode({'m': args.machine, 't': args.token, 'info': json.dumps(sysinfo())})
                d = http('GET', f"{server}/api/fleet/pull?{q}", timeout=20)
            if isinstance(d, dict) and d.get('_http') == 429:
                idle = max(idle, 61)  # سهمیه تمام شده → حالت آرام تا ریست نیمه‌شب UTC
                time.sleep(60); continue
            if not d.get('ok'):
                log('AUTH', f"{R}احراز هویت ناموفق — شناسه/توکن را چک کن", R)
                time.sleep(15); continue
            if fails:
                log('LINK', f"{G}اتصال دوباره برقرار شد ✅"); fails = 0
            cmds = d.get('cmds', [])
            if cmds:
                idle = 0  # فعالیت → برگشت به حالت تند
            else:
                idle = idle + 1
            if cmds: BUSY.set()   # شروع اجرای دستورها — هارت‌بیت فعال شود
            for c in cmds:
                cmd, cid, by = c.get('cmd', ''), c.get('id', ''), c.get('by', 'user')
                log('EXEC', f"{Y}$ {cmd}{N}  (از: {by})")
                code, out, err = run_cmd(cmd)
                preview = (out or err).strip().splitlines()
                for ln in preview[:6]:
                    print(f"       {G}│{N} {ln[:160]}", flush=True)
                if len(preview) > 6:
                    print(f"       {G}│{N} … ({len(preview)-6} خط دیگر)", flush=True)
                try:
                    http('POST', f"{server}/api/fleet/result",
                         {'m': args.machine, 't': args.token, 'id': cid,
                          'code': code, 'out': out, 'err': err, 'done': True}, timeout=20)
                    log('DONE', f"{G}✔ نتیجه ارسال شد (کد خروج: {code})")
                except Exception as e:
                    log('SEND', f"{R}خطا در ارسال نتیجه: {e}", R)
            BUSY.clear()  # اجرای بچ تمام شد — هارت‌بیت به خواب می‌رود
            # پولینگ تطبیقی: بیکاری طولانی = ۲۰ثانیه‌ای (۴هزار درخواست/روز)؛ تازه‌فعال = تند
            slow = 20.0 if idle > 60 else (8.0 if idle > 20 else args.interval)
            time.sleep(slow)
        except KeyboardInterrupt:
            print(f"\n{C}👋 کانکتور متوقف شد — ماشین آفلاین می‌شود{N}")
            break
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
            fails += 1
            wait = min(30, 4 * fails)
            log('NET', f"{R}قطع ارتباط ({e}) — تلاش مجدد تا {wait} ثانیه", R)
            time.sleep(wait)
        except Exception as e:
            fails += 1
            log('ERR', f"{R}خطای غیرمنتظره: {e}", R)
            time.sleep(10)

if __name__ == '__main__':
    try:
        os.makedirs('/srv/work', exist_ok=True)  # ورک‌اسپیس ایجنت — همیشه آماده
    except Exception:
        pass
    main()
