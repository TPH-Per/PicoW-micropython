# main.py — Pico W (AP Wi-Fi + Web UI + DHT11) cho DƯỢC PHẨM (VN)
# Giữ cách đọc DHT11 đơn giản: try/except + sleep(2) như đoạn bạn đã test OK.

import network, time, uasyncio as asyncio, json
from machine import Pin
import dht

# ===== CẤU HÌNH =====
AP_SSID = "PicoPharma"
AP_PASS = "12345678"           # >= 8 ký tự
READ_PERIOD_S = 2              # DHT11: tối thiểu 2 giây giữa 2 lần đo
BLINK_MS = 150                 # tốc độ nháy khi BÁO CHÁY

# Ngưỡng cho dược phẩm (tham khảo)
THRESH_SAFE_T_MAX = 25.0       # °C
THRESH_SAFE_H_MAX = 60.0       # %RH
THRESH_FIRE_T     = 55.0       # °C
THRESH_FIRE_H     = 90.0       # %RH

# Phần cứng
DHT_PIN = 2                    # GP2 (chân vật lý #4)
LED_PRODUCT_PIN = 15           # LED ngoài: "Nguy hại sản phẩm"
LED_PICO = Pin("LED", Pin.OUT) # LED onboard: "Báo cháy"

# ===== KHỞI TẠO =====
sensor = dht.DHT11(Pin(DHT_PIN))   # Nếu dùng DHT22: dht.DHT22(Pin(DHT_PIN))
led_prod = Pin(LED_PRODUCT_PIN, Pin.OUT)
LED_PICO.off(); led_prod.off()

state = {
    "temp": None, "hum": None, "mode": "ĐANG KHỞI ĐỘNG",
    "updated": 0, "err": None, "err_count": 0, "ok_streak": 0
}

# ===== HÀM TIỆN ÍCH =====
def calc_mode(t, h):
    if t is None or h is None:
        return "LỖI CẢM BIẾN"
    if (t >= THRESH_FIRE_T) or (h >= THRESH_FIRE_H):
        return "BÁO CHÁY"
    if (t >= THRESH_SAFE_T_MAX) or (h >= THRESH_SAFE_H_MAX):
        return "NGUY HẠI SẢN PHẨM"
    return "BÌNH THƯỜNG"

# ===== NHIỆM VỤ: ĐỌC CẢM BIẾN & ĐIỀU KHIỂN LED =====
async def task_sensor():
    print("[INFO] Bắt đầu task_sensor(), kỳ đo mỗi %d giây" % READ_PERIOD_S)
    last_toggle = time.ticks_ms()

    while True:
        try:
            sensor.measure()
            t = float(sensor.temperature())   # như đoạn code bạn test
            h = float(sensor.humidity())

            state["temp"] = t
            state["hum"]  = h
            state["mode"] = calc_mode(t, h)
            state["updated"] = time.time()
            state["err"] = None
            state["ok_streak"] += 1
            state["err_count"] = 0

            print("T=%.1f°C  H=%.1f%%  Mode=%s  (ok_streak=%d)"
                  % (t, h, state["mode"], state["ok_streak"]))

        except Exception as e:
            state["temp"] = None
            state["hum"]  = None
            state["mode"] = "LỖI CẢM BIẾN"
            state["updated"] = time.time()
            state["err"] = "%s: %s" % (type(e).__name__, str(e))
            state["err_count"] += 1
            state["ok_streak"] = 0
            print("Read err:", state["err"], "(err_count=%d)" % state["err_count"])

        # Điều khiển đèn theo mode
        if state["mode"] == "BÁO CHÁY":
            led_prod.on()   # vẫn bật LED nguy hại
            # Nhấp nháy LED onboard nhanh
            now = time.ticks_ms()
            if time.ticks_diff(now, last_toggle) >= BLINK_MS:
                LED_PICO.value(1 - LED_PICO.value())
                last_toggle = now
        elif state["mode"] == "NGUY HẠI SẢN PHẨM":
            LED_PICO.off()
            led_prod.on()
        elif state["mode"] == "BÌNH THƯỜNG":
            LED_PICO.off()
            led_prod.off()
        else:
            # LỖI CẢM BIẾN / KHỞI ĐỘNG: tắt hết
            LED_PICO.off()
            led_prod.off()

        # giữ đúng nhịp 2s như đoạn gốc
        for _ in range(int(READ_PERIOD_S*1000/20)):
            # vẫn cho LED nháy mượt khi FIRE
            if state["mode"] == "BÁO CHÁY":
                now = time.ticks_ms()
                if time.ticks_diff(now, last_toggle) >= BLINK_MS:
                    LED_PICO.value(1 - LED_PICO.value())
                    last_toggle = now
            await asyncio.sleep_ms(20)

# ===== NHIỆM VỤ: WEB SERVER (AP MODE) =====
HTML = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Giám sát Dược phẩm - Pico W</title>
<style>
:root{--bg:#0b1020;--card:#121a35;--ink:#e8eeff;--muted:#a9b4d4;--ok:#55d39e;--warn:#ffcf5a;--danger:#ff7a7a}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial;background:var(--bg);color:var(--ink)}
.wrap{max-width:760px;margin:24px auto;padding:16px}
.card{background:var(--card);border:1px solid #2a355b;border-radius:14px;padding:16px;box-shadow:0 10px 28px rgba(0,0,0,.4)}
h1{margin:0 0 8px;font-size:22px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}
.box{border:1px solid #2a355b;border-radius:12px;padding:12px;text-align:center}
.big{font-size:32px;font-weight:800}
.badge{display:inline-block;padding:6px 10px;border-radius:999px;border:1px solid #2a355b;margin-top:6px}
.safe{background:color-mix(in oklab,var(--ok) 20%,transparent)}
.hazard{background:color-mix(in oklab,var(--warn) 25%,transparent)}
.fire{background:color-mix(in oklab,var(--danger) 25%,transparent)}
.err{background:color-mix(in oklab,var(--danger) 20%,transparent)}
small{color:var(--muted)}
footer{margin-top:14px;color:var(--muted);font-size:12px}
.kv{display:grid;grid-template-columns:140px 1fr;gap:6px;margin-top:8px}
.kv div:first-child{color:var(--muted)}
.btn{display:inline-block;margin-top:10px;padding:8px 12px;border:1px solid #2a355b;border-radius:10px;color:var(--ink);text-decoration:none}
</style></head>
<body><div class="wrap">
  <div class="card">
    <h1>Giám sát Nhiệt độ & Độ ẩm — Dược phẩm</h1>
    <small>SSID: PicoPharma · Truy cập: http://192.168.4.1 · Tự làm mới mỗi 3 giây</small>
    <div class="grid">
      <div class="box"><div>Nhiệt độ (°C)</div><div id="t" class="big">--.-</div></div>
      <div class="box"><div>Độ ẩm (%RH)</div><div id="h" class="big">--.-</div></div>
    </div>
    <div class="box" style="margin-top:12px;">
      <div>Trạng thái</div>
      <div id="mode" class="badge">ĐANG KHỞI ĐỘNG</div>
      <div class="kv">
        <div>Cập nhật:</div><div><span id="upd">--</span></div>
        <div>Lỗi gần nhất:</div><div><span id="err">Không</span></div>
        <div>Số lỗi liên tiếp:</div><div><span id="errc">0</span></div>
      </div>
      <div style="margin-top:6px;">
        <small>Cảnh báo dược phẩm: ≥25°C hoặc ≥60%RH → <b>Nguy hại</b> · ≥55°C/90%RH → <b>Báo cháy</b></small>
      </div>
    </div>
    <a class="btn" href="/json" target="_blank">Xem dữ liệu JSON</a>
    <footer>Cảm biến: DHT11 (khuyến nghị DHT22/SHT31 cho độ chính xác cao hơn)</footer>
  </div>
</div>
<script>
function fmt(ts){
  if(!ts) return "--";
  const d=new Date(ts*1000);
  return d.toLocaleString();
}
async function refresh(){
  try{
    const r = await fetch('/json'); const j = await r.json();
    const t = document.getElementById('t'), h = document.getElementById('h'),
          m = document.getElementById('mode'), u = document.getElementById('upd'),
          e = document.getElementById('err'), c = document.getElementById('errc');

    t.textContent = (j.temp===null)?'--.-':Number(j.temp).toFixed(1);
    h.textContent = (j.hum===null)?'--.-':Number(j.hum).toFixed(1);

    m.textContent = j.mode; m.className='badge';
    if(j.mode==='BÌNH THƯỜNG') m.classList.add('safe');
    else if(j.mode==='NGUY HẠI SẢN PHẨM') m.classList.add('hazard');
    else if(j.mode==='BÁO CHÁY') m.classList.add('fire');
    else m.classList.add('err');

    u.textContent = fmt(j.updated||0);
    e.textContent = j.err ? j.err : 'Không';
    c.textContent = j.err_count ?? 0;
  }catch(x){}
}
refresh(); setInterval(refresh, 3000);
</script></body></html>
"""

async def handle_client(reader, writer):
    try:
        req = await reader.readline()
        if not req: return
        # Đọc bỏ headers còn lại
        while True:
            line = await reader.readline()
            if not line or line == b"\r\n": break

        req_line = req.decode()
        path = req_line.split(" ")[1] if " " in req_line else "/"

        if path == "/json":
            body = json.dumps(state)
            hdr  = "HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nCache-Control: no-cache\r\n\r\n"
            await writer.awrite(hdr + body)
        else:
            hdr  = "HTTP/1.0 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-cache\r\n\r\n"
            await writer.awrite(hdr + HTML)
    except Exception as e:
        # Log lỗi HTTP để bắt bệnh
        print("[HTTP ERR]", type(e).__name__, e)
    finally:
        try:
            await writer.aclose()
        except:
            pass

async def task_http():
    srv = await asyncio.start_server(handle_client, "0.0.0.0", 80)
    print("HTTP server chạy tại http://192.168.4.1")
    while True:
        await asyncio.sleep(3600)   # giữ server sống

# ===== BẬT AP MODE =====
def start_ap():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    try:
        ap.config(ssid=AP_SSID, password=AP_PASS)  # Pico W: ssid/password
    except Exception:
        try:
            ap.config(essid=AP_SSID, password=AP_PASS)  # fallback nếu firmware cũ
        except:
            ap.config(ssid=AP_SSID)  # open AP
    while not ap.active():
        time.sleep_ms(100)
    print("AP:", ap.ifconfig())  # ('192.168.4.1', ...)

# ===== CHẠY =====
start_ap()

async def main():
    await asyncio.gather(task_sensor(), task_http())

asyncio.run(main())

