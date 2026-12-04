import os
import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = "8913779130:AAEG3gPcPjVg5Qy1pb3DM0fETB9PVawUDfs"
TEACHER_ID = 8131627501

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
test_data = {"active": False, "correct": {}, "submissions": {}}

HTML_PAGE = """<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Test</title>
<script src="https://telegram.org"></script>
<style>
body{font-family:sans-serif;background:var(--tg-theme-bg-color,#fff);color:var(--tg-theme-text-color,#000);padding:20px;margin:0}
.box{max-width:450px;margin:0 auto}
input{width:100%;padding:14px;font-size:16px;border:2px solid #0088cc;border-radius:10px;box-sizing:border-box;margin:15px 0}
.btn{width:100%;padding:14px;background:#0088cc;color:#fff;border:none;border-radius:10px;font-size:16px;font-weight:bold;cursor:pointer}
.btn-green{background:#28a745;margin-top:20px}
.q-row{display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid #e0e0e0}
.q-num{font-weight:bold;font-size:18px;width:35px}
.opts{display:flex;gap:10px}
.opt{width:44px;height:44px;border-radius:50%;border:2px solid #0088cc;background:transparent;color:var(--tg-theme-text-color,#0088cc);font-weight:bold;font-size:16px;cursor:pointer}
.opt.active{background:#0088cc;color:#fff}
.hidden{display:none}
</style>
</head>
<body>
<div class="box">
<div id="step-name">
<h3 style="text-align:center">👤 Ro'yxatdan o'tish</h3>
<input type="text" id="fullname" placeholder="Ism va familiyangiz...">
<button class="btn" onclick="goToTest()">Davom etish ➡️</button>
</div>
<div id="step-test" class="hidden">
<h3 style="text-align:center">📝 Javoblar varaqasi</h3>
<p id="student-label" style="text-align:center;color:#0088cc;font-weight:bold"></p>
<div id="questions"></div>
<button class="btn btn-green" id="send-btn" onclick="submitTest()">✅ Javoblarni yuborish</button>
</div>
</div>
<script>
const tg = window.Telegram ? window.Telegram.WebApp : null;
if (tg) tg.expand();
const qCount = parseInt((tg && tg.initDataUnsafe && tg.initDataUnsafe.start_param) || new URLSearchParams(location.search).get('count')) || 10;
const answers = {};
let studentName = "";

function showMsg(txt, closeAfter) {
    if (tg && tg.showAlert) {
        tg.showAlert(txt, () => { if (closeAfter && tg.close) tg.close(); });
    } else {
        alert(txt);
        if (closeAfter && tg && tg.close) tg.close();
    }
}

function goToTest() {
    studentName = document.getElementById('fullname').value.trim();
    if (studentName.length < 3) { showMsg("Ism va familiyangizni kiriting!", false); return; }
    document.getElementById('step-name').classList.add('hidden');
    document.getElementById('step-test').classList.remove('hidden');
    document.getElementById('student-label').innerText = "O'quvchi: " + studentName;
    const c = document.getElementById('questions');
    c.innerHTML = "";
    for (let i = 1; i <= qCount; i++) {
        const r = document.createElement('div');
        r.className = 'q-row';
        r.innerHTML = `<div class="q-num">${i}.</div>`;
        const d = document.createElement('div');
        d.className = 'opts';
        ['A', 'B', 'C', 'D'].forEach(l => {
            const b = document.createElement('button');
            b.className = 'opt';
            b.innerText = l;
            b.onclick = () => {
                Array.from(d.children).forEach(x => x.classList.remove('active'));
                b.classList.add('active');
                answers[i] = l;
            };
            d.appendChild(b);
        });
        r.appendChild(d);
        c.appendChild(r);
    }
}

async function submitTest() {
    if (Object.keys(answers).length < qCount) { showMsg("Barcha savollarga javob belgilang!", false); return; }
    const btn = document.getElementById('send-btn');
    btn.disabled = true;
    btn.innerText = "Yuborilmoqda...";
    const user = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : { id: Math.floor(Math.random() * 1000000) };
    try {
        const res = await fetch('/api/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: user.id, name: studentName, answers: answers })
        });
        const data = await res.json();
        if (data.ok) { showMsg("✅ Javoblaringiz ustozga yuborildi!", true); }
        else { showMsg("⚠️ " + data.error, true); }
    } catch (e) {
        showMsg("Xatolik yuz berdi!", false);
        btn.disabled = false;
        btn.innerText = "✅ Javoblarni yuborish";
    }
}
</script>
</body>
</html>"""

async def serve_html(request):
    return web.Response(text=HTML_PAGE, content_type='text/html')

async def handle_submit(request):
    if not test_data["active"]:
        return web.json_response({"ok": False, "error": "Test yakunlangan!"})
    data = await request.json()
    uid = str(data.get("user_id"))
    name = data.get("name")
    ans = data.get("answers", {})
    if uid in test_data["submissions"]:
        return web.json_response({"ok": False, "error": "Siz allaqachon topshirgansiz!"})
    score = sum(1 for k, v in test_data["correct"].items() if ans.get(k) == v)
    total = len(test_data["correct"])
    test_data["submissions"][uid] = {"name": name, "score": score}
    await bot.send_message(TEACHER_ID, f"📥 **Yangi javob!**\n👤 {name}: **{score}/{total}**", parse_mode="Markdown")
    return web.json_response({"ok": True})

@dp.message(Command("start"))
async def cmd_start(m: types.Message):
    await m.answer("Test yaratish: `/yangi ABCD...`", parse_mode="Markdown")

@dp.message(Command("yangi"))
async def cmd_new(m: types.Message):
    if m.from_user.id != TEACHER_ID: return
    parts = m.text.split()
    if len(parts) < 2:
        await m.answer("Masalan: `/yangi ABCDABCDAB`", parse_mode="Markdown")
        return
    keys = parts[1].upper()
    test_data.update({"active": True, "correct": {str(i+1): keys[i] for i in range(len(keys))}, "submissions": {}})
    cnt = len(keys)
    me = await bot.get_me()
    domain = "soliq-test." + "onrender.com"
    app_url = f"https://{domain}/?count={cnt}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📝 Testni ochish ({cnt} ta)", web_app=WebAppInfo(url=app_url))],
        [InlineKeyboardButton(text="📤 Guruhga yuborish", switch_inline_query=f"test_{cnt}")],
        [InlineKeyboardButton(text="🛑 Testni yakunlash", callback_data="finish")]
    ])
    await m.answer(f"✅ **Test tayyor ({cnt} ta savol)!**\n\n1️⃣ O'zingiz sinab ko'rish uchun: **Testni ochish**\n2️⃣ Guruhga tashlash uchun: **Guruhga yuborish** tugmasini bosing 👇", reply_markup=kb, parse_mode="Markdown")

@dp.inline_query()
async def inline_test(q: types.InlineQuery):
    cnt = len(test_data["correct"]) or 10
    me = await bot.get_me()
    res = types.InlineQueryResultArticle(
        id="1", title=f"📝 Yangi test ({cnt} ta savol)",
        input_message_content=types.InputTextMessageContent(message_text=f"📢 **DIQQAT! YANGI TEST BOSHLANDI!**\nDoskadagi {cnt} ta savolning javobini belgilang 👇", parse_mode="Markdown"),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"📝 Testni boshlash ({cnt} ta)", url=f"https://t.me{me.username}?startapp={cnt}")]])
    )
    await q.answer([res], cache_time=1)

@dp.callback_query(F.data == "finish")
async def cb_fin(c: types.CallbackQuery):
    if c.from_user.id != TEACHER_ID: return
    test_data["active"] = False
    subs = sorted(test_data["submissions"].values(), key=lambda x: x["score"], reverse=True)
    if not subs:
        await c.message.answer("Hech kim ishlamadi.")
        return
    tot = len(test_data["correct"])
    medals = ["🥇", "🥈", "🥉"]
    rep = "🏆 **TEST NATIJALARI**\n\n" + "\n".join(f"{medals[i] if i<3 else str(i+1)+'.'} **{s['name']}** — {s['score']}/{tot}" for i, s in enumerate(subs))
    rep += "\n\n🔑 **Kalitlar:** " + ", ".join(f"{k}-{v}" for k, v in test_data["correct"].items())
    await c.message.answer(rep, parse_mode="Markdown")
    await c.answer()

async def main():
    app = web.Application()
    app.router.add_get('/', serve_html)
    app.router.add_post('/api/submit', handle_submit)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, '0.0.0.0', int(os.environ.get("PORT", 8080))).start()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
