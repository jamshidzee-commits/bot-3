"""Oldi sotdi: kanal uchun e'lonlar boti (oldi-sotdi).

- Sotuvchi botda forma to'ldiradi (nom, toifa, narx, manzil, mo'ljal, rasm).
- Telefon raqami FAQAT Telegram'ning "kontakt yuborish" tugmasi orqali olinadi (qo'lda yozib bo'lmaydi).
- Har bir e'lon avval adminga (kanal egasiga) tasdiqlash uchun keladi.
- E'lon berish uchun foydalanuvchi kanalga NEED ta odam taklif qilishi kerak (shaxsiy havola orqali).
- "Sotildi" tugmasi: postdan telefon va manzil o'chadi.
"""
import os, re, json, time, html, base64, hashlib, requests
from urllib.parse import quote
from cryptography.fernet import Fernet

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = os.environ.get("CHANNEL_ID") or "@oldisotdichennel"
CHANNEL_LINK = "https://t.me/" + CHANNEL.lstrip("@") if CHANNEL.startswith("@") else ""
NEED = int(os.environ.get("INVITES_NEEDED") or 5)
PASS_ADS = int(os.environ.get("DAILY_LIMIT") or 3)   # bitta paketda nechta e'lon
PASS_HOURS = 24                                       # paket necha soat amal qiladi
MAX_PHOTOS = 8
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.jpg")
BOT_USER = os.environ.get("BOT_USERNAME") or "Oldisotdichennel_bot"
SELL_MARKUP = {"inline_keyboard": [[{"text": "➕ E'lon berish / Подать объявление", "url": f"https://t.me/{BOT_USER}"}]]}
SELL_LINE = f'➕ <a href="https://t.me/{BOT_USER}">E\'lon berish / Подать объявление</a>'
RUN_SECONDS = int(os.environ.get("RUN_SECONDS") or 55 * 60)
STATE = os.environ.get("STATE_FILE") or "state.json"
TG = f"https://api.telegram.org/bot{TOKEN}/"
# Telefon raqami state.json'da faqat shifrlangan holda (tasdiqlashni kutayotganda) turadi.
FERNET = Fernet(base64.urlsafe_b64encode(hashlib.sha256(TOKEN.encode()).digest()))

CATS = {  # kalit: (emoji, uz, ru, hashtag)
    "auto": ("🚗", "Avto", "Авто", "avto"),
    "estate": ("🏠", "Ko'chmas mulk", "Недвижимость", "kochmas_mulk"),
    "electro": ("📱", "Elektronika", "Электроника", "elektronika"),
    "clothes": ("👕", "Kiyim-kechak", "Одежда", "kiyim"),
    "home": ("🛋", "Uy-ro'zg'or", "Дом и быт", "uy_rozgor"),
    "service": ("🛠", "Xizmatlar", "Услуги", "xizmatlar"),
    "other": ("📦", "Boshqa", "Другое", "boshqa"),
}

REGIONS = {  # kalit: (uz, ru, hashtag)
    "tashkent": ("Toshkent shahri", "Ташкент (город)", "Toshkent"),
    "tashobl": ("Toshkent viloyati", "Ташкентская обл.", "Toshkent_viloyati"),
    "samarkand": ("Samarqand", "Самарканд", "Samarqand"),
    "bukhara": ("Buxoro", "Бухара", "Buxoro"),
    "andijan": ("Andijon", "Андижан", "Andijon"),
    "fergana": ("Farg'ona", "Фергана", "Fargona"),
    "namangan": ("Namangan", "Наманган", "Namangan"),
    "kashkadarya": ("Qashqadaryo", "Кашкадарья", "Qashqadaryo"),
    "surkhandarya": ("Surxondaryo", "Сурхандарья", "Surxondaryo"),
    "khorezm": ("Xorazm", "Хорезм", "Xorazm"),
    "navoi": ("Navoiy", "Навои", "Navoiy"),
    "jizzakh": ("Jizzax", "Джизак", "Jizzax"),
    "syrdarya": ("Sirdaryo", "Сырдарья", "Sirdaryo"),
    "karakalpak": ("Qoraqalpog'iston", "Каракалпакстан", "Qoraqalpogiston"),
}

T = {
    "uz": {
        "lang_prompt": "Tilni tanlang / Выберите язык",
        "welcome": "Assalomu alaykum! 👋\nBu yerda e'lon berishingiz mumkin. Pastdagi tugmalardan foydalaning.",
        "btn_new": "➕ E'lon berish", "btn_my": "📋 E'lonlarim", "btn_link": "🔗 Taklif havolam", "btn_lang": "🌐 Til / Язык",
        "btn_share": "📤 Do'stlarga yuborish", "btn_cancel": "❌ Bekor qilish", "btn_back": "⬅️ Orqaga", "btn_skip": "⏭ O'tkazib yuborish", "btn_done": "✅ Tayyor", "btn_phone": "📞 Raqamni yuborish",
        "locked": "🔒 E'lon berish uchun kanalga {n} ta odamni taklif qiling.\n\nSizning havolangiz:\n{link}\n\nHozircha: {k}/{n}\nOdamlar shu havola orqali kanalga qo'shilishi va kanalda qolishi kerak.",
        "unlocked": "🎉 Tabriklaymiz! {n} ta odam qo'shildi. Endi {h} soat ichida {m} tagacha e'lon berishingiz mumkin. Keyin yana e'lon berish uchun qaytadan {n} ta yangi odam taklif qilish kerak.",
        "warn": "ℹ️ Eslatma: kanalga {n} ta odamni taklif qilsangiz, {h} soat ichida {m} tagacha e'lon bera olasiz (hozircha {k}/{n}). Avval formani to'ldiring, odamlar qo'shilgach e'lon avtomatik tekshirishga ketadi.",
        "saved_waiting": "✅ E'loningiz saqlandi. U tekshirishga {n} ta yangi odam kanalga qo'shilgach avtomatik yuboriladi.\n\nSizning havolangiz:\n{link}\n\nHozircha: {k}/{n}",
        "progress": "👥 Yangi a'zo qo'shildi: {k}/{n}",
        "link_msg": "Sizning taklif havolangiz:\n{link}\n\nQo'shilganlar: {k}/{n}",
        "ask_title": "Nima sotmoqchisiz? Qisqa nom yozing (masalan: iPhone 13, 128 GB).",
        "ask_cat": "Toifani tanlang:",
        "ask_price": "Narxini yozing (masalan: 5 000 000 so'm yoki kelishiladi).",
        "ask_reg": "Qaysi viloyat / shahar? Tanlang:",
        "btn_city": "📍 Shahar bo'yicha",
        "city_pick": "📍 Viloyat / shaharni tanlang:",
        "city_cat": "📍 {r}\nToifani tanlang:",
        "city_all": "📋 Hammasi",
        "city_empty": "Bu yerda hozircha e'lonlar yo'q.",
        "city_list": "📍 {r} · {c}\nSo'nggi e'lonlar (bosing — kanalda ochiladi):",
        "ask_addr": "Manzilni yozing (shahar, tuman).",
        "ask_svc": "Xizmat qayerda ko'rsatiladi?",
        "svc_visit": "🚚 Uyga chiqaman", "svc_shop": "🏢 Ustaxona / ofisda", "svc_both": "🚚+🏢 Ikkalasi ham",
        "ask_addr_shop": "Ustaxona / ofis manzilini yozing (shahar, tuman).",
        "ask_land": "Mo'ljalni yozing (masalan: bozor yonida) yoki pastdagi tugma orqali joylashuvni yuboring.",
        "btn_loc": "📍 Joylashuvni yuborish", "map_link": "Xaritada / На карте",
        "ask_info": "Qo'shimcha ma'lumot yozing (masalan: holati, sabab, kelishuv mumkinligi) yoki «⏭ O'tkazib yuborish» tugmasini bosing.",
        "ask_photo": "Rasm yoki video yuboring (jami {m} tagacha). Rasm bo'lmasa — «✅ Tayyor» tugmasini bosing (rasmsiz ham bo'ladi).",
        "photo_ok": "Qabul qilindi: {k}/{m}",
        "need_photo": "Kamida 1 ta rasm yoki video yuboring.",
        "ask_phone": "Oxirgi qadam: telefon raqamingizni Telegram orqali tasdiqlang. Pastdagi tugmani bosing. Qo'lda yozilgan raqam qabul qilinmaydi.",
        "bad_contact": "Faqat o'zingizning raqamingizni yuborishingiz mumkin. Pastdagi tugmani bosing.",
        "too_long": "Juda uzun matn. Qisqaroq yozing (eng ko'pi {m} belgi).",
        "text_only": "Iltimos, matn yozing.",
        "sent": "✅ E'loningiz tekshirishga yuborildi. Tasdiqlangach kanalda chiqadi.",
        "limit": "Bir vaqtda {n} tadan ortiq e'lon kutishi mumkin emas. Avval mavjudlarini o'chiring yoki ular yuborilishini kuting.",
        "approved": "✅ E'loningiz kanalga joylandi:\n{url}",
        "rejected": "❌ E'loningiz rad etildi.\nSabab: {reason}",
        "my_empty": "Sizda e'lonlar yo'q.",
        "my_title": "Sizning e'lonlaringiz. ✏️ o'zgartirish, ✅ sotildi, 🗑 o'chirish:",
        "sold_btn": "✅ Sotildi: {t}",
        "sold_ok": "✅ E'lon «sotildi» deb belgilandi, aloqa ma'lumotlari o'chirildi.",
        "cancelled": "Bekor qilindi.",
        "lang_set": "Til o'rnatildi.",
        "sold_label": "✅ SOTILDI",
        "vip_wait": "⏳ {n} soat ichidagi e'lon limiti ({m} ta) tugadi. Keyinroq urinib ko'ring.",
        "st_live": "🟢 kanalda", "st_pending": "⏳ tekshiruvda", "st_waiting": "👥 taklif kutilmoqda",
        "sold_short": "Sotildi", "f_title": "Nomi", "f_price": "Narxi", "f_addr": "Manzil", "f_reg": "Viloyat", "f_land": "Mo'ljal", "f_cat": "Toifa",
        "edit_pick": "Nimani o'zgartiramiz?\n(Rasm yoki videoni o'zgartirish uchun e'lonni 🗑 o'chirib, qaytadan bering.)",
        "edit_ask": "Yangi qiymatni yozing:",
        "edit_done": "✅ E'lon yangilandi.",
        "deleted": "🗑 E'lon o'chirildi.",
        "fwd_hint": "👇 Bir nechta do'stga birdaniga yuborish: pastdagi xabarni bosib turing → «Переслать» → kerakli chatlarni belgilang → yuboring.",
    },
    "ru": {
        "lang_prompt": "Tilni tanlang / Выберите язык",
        "welcome": "Здравствуйте! 👋\nЗдесь можно подать объявление. Пользуйтесь кнопками ниже.",
        "btn_new": "➕ Подать объявление", "btn_my": "📋 Мои объявления", "btn_link": "🔗 Моя ссылка", "btn_lang": "🌐 Til / Язык",
        "btn_share": "📤 Отправить друзьям", "btn_cancel": "❌ Отмена", "btn_back": "⬅️ Назад", "btn_skip": "⏭ Пропустить", "btn_done": "✅ Готово", "btn_phone": "📞 Отправить номер",
        "locked": "🔒 Чтобы подать объявление, пригласите в канал {n} человек.\n\nВаша ссылка:\n{link}\n\nПока: {k}/{n}\nЛюди должны вступить в канал по этой ссылке и остаться в нём.",
        "unlocked": "🎉 Поздравляем! Вступили {n} человек. Теперь в течение {h} часов можно подать до {m} объявлений. Чтобы подавать дальше, нужно снова пригласить {n} новых человек.",
        "warn": "ℹ️ Напоминание: если пригласите в канал {n} человек, то в течение {h} часов сможете подать до {m} объявлений (пока {k}/{n}). Сначала заполните форму, а когда люди вступят, объявление автоматически уйдёт на проверку.",
        "saved_waiting": "✅ Объявление сохранено. Оно автоматически уйдёт на проверку, когда в канал вступят {n} новых человек.\n\nВаша ссылка:\n{link}\n\nПока: {k}/{n}",
        "progress": "👥 Новый участник: {k}/{n}",
        "link_msg": "Ваша ссылка-приглашение:\n{link}\n\nВступили: {k}/{n}",
        "ask_title": "Что продаёте? Напишите короткое название (например: iPhone 13, 128 GB).",
        "ask_cat": "Выберите категорию:",
        "ask_price": "Напишите цену (например: 5 000 000 сум или договорная).",
        "ask_reg": "Какая область / город? Выберите:",
        "btn_city": "📍 По городам",
        "city_pick": "📍 Выберите область / город:",
        "city_cat": "📍 {r}\nВыберите категорию:",
        "city_all": "📋 Все",
        "city_empty": "Пока здесь нет объявлений.",
        "city_list": "📍 {r} · {c}\nПоследние объявления (нажмите — откроется в канале):",
        "ask_addr": "Напишите адрес (город, район).",
        "ask_svc": "Где вы оказываете услугу?",
        "svc_visit": "🚚 Выезжаю к клиенту", "svc_shop": "🏢 В мастерской / офисе", "svc_both": "🚚+🏢 И то и другое",
        "ask_addr_shop": "Напишите адрес мастерской / офиса (город, район).",
        "ask_land": "Напишите ориентир (например: возле рынка) или отправьте геолокацию кнопкой ниже.",
        "btn_loc": "📍 Отправить локацию", "map_link": "Xaritada / На карте",
        "ask_info": "Напишите дополнительную информацию (например: состояние, причина продажи, торг) или нажмите «⏭ Пропустить».",
        "ask_photo": "Отправьте фото или видео (всего до {m}). Когда закончите, нажмите «✅ Готово».",
        "photo_ok": "Принято: {k}/{m}",
        "need_photo": "Отправьте хотя бы 1 фото или видео.",
        "ask_phone": "Последний шаг: подтвердите номер телефона через Telegram. Нажмите кнопку ниже. Номер, написанный вручную, не принимается.",
        "bad_contact": "Можно отправить только свой номер. Нажмите кнопку ниже.",
        "too_long": "Слишком длинный текст. Напишите короче (не больше {m} символов).",
        "text_only": "Пожалуйста, напишите текстом.",
        "sent": "✅ Ваше объявление отправлено на проверку. После одобрения оно появится в канале.",
        "limit": "Нельзя держать в ожидании больше {n} объявлений одновременно. Сначала удалите имеющиеся или дождитесь их отправки.",
        "approved": "✅ Ваше объявление опубликовано в канале:\n{url}",
        "rejected": "❌ Ваше объявление отклонено.\nПричина: {reason}",
        "my_empty": "У вас нет объявлений.",
        "my_title": "Ваши объявления. ✏️ изменить, ✅ продано, 🗑 удалить:",
        "sold_btn": "✅ Продано: {t}",
        "sold_ok": "✅ Объявление отмечено как «продано», контакты удалены.",
        "cancelled": "Отменено.",
        "lang_set": "Язык установлен.",
        "sold_label": "✅ ПРОДАНО",
        "vip_wait": "⏳ Лимит объявлений за {n} ч ({m} шт.) исчерпан. Попробуйте позже.",
        "st_live": "🟢 в канале", "st_pending": "⏳ на проверке", "st_waiting": "👥 ждёт приглашений",
        "sold_short": "Продано", "f_title": "Название", "f_price": "Цена", "f_addr": "Адрес", "f_reg": "Область", "f_land": "Ориентир", "f_cat": "Категория",
        "edit_pick": "Что меняем?\n(Чтобы изменить фото или видео, 🗑 удалите объявление и подайте заново.)",
        "edit_ask": "Напишите новое значение:",
        "edit_done": "✅ Объявление обновлено.",
        "deleted": "🗑 Объявление удалено.",
        "fwd_hint": "👇 Чтобы отправить сразу нескольким друзьям: зажмите сообщение ниже → «Переслать» → отметьте нужные чаты → отправьте.",
    },
}


# ---------------------------------------------------------------- Telegram API
def api(method, **params):
    for _ in range(3):
        try:
            r = requests.post(TG + method, json=params, timeout=60)
            d = r.json()
        except Exception as e:  # tarmoq xatosi
            print("tarmoq xato", method, e)
            time.sleep(2)
            continue
        if d.get("ok"):
            return d["result"]
        if d.get("error_code") == 429:
            time.sleep(int(d.get("parameters", {}).get("retry_after", 3)) + 1)
            continue
        if d.get("error_code") == 409:  # boshqa nusxa ishlayapti
            time.sleep(5)
            continue
        print("API xato", method, d.get("description"))
        return None
    return None


# ---------------------------------------------------------------- holat
def new_state():
    return {"offset": 0, "next_id": 1, "admin": None, "users": {}, "ads": {}, "drafts": {}, "edit": {}, "credited": {}, "links": {}, "admin_wait": None}


def load():
    try:
        s = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        s = {}
    base = new_state()
    base.update(s)
    return base


def save():
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


S = load()
S.setdefault("vip_codes", {})
S.setdefault("apost", {})   # admin: kanalga tez joylash uchun tayyorlanayotgan post


def user(uid):
    u = S["users"].setdefault(str(uid), {"lang": None, "link": None, "invited": [], "unlocked": False})
    u.setdefault("used_inv", [])    # oldingi paketlarga sarflangan taklif qilinganlar
    u.setdefault("pass_until", 0)   # paket tugash vaqti
    u.setdefault("pass_used", 0)    # paketda yuborilgan e'lonlar soni
    return u


def tr(uid, key, **kw):
    lang = user(uid).get("lang") or "uz"
    return T[lang][key].format(**kw) if kw else T[lang][key]


def e(x):
    return html.escape(str(x), quote=False)


def is_admin(uid):
    return S.get("admin") and str(uid) == str(S["admin"])


def ensure_admin():
    env = os.environ.get("ADMIN_CHAT_ID")
    if env:
        S["admin"] = str(env)
        return
    res = api("getChatAdministrators", chat_id=CHANNEL) or []
    for a in res:
        if a.get("status") == "creator":
            S["admin"] = str(a["user"]["id"])
            return


# ---------------------------------------------------------------- klaviaturalar
def menu_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_new")}], [{"text": tr(uid, "btn_my")}, {"text": tr(uid, "btn_link")}],
                         [{"text": tr(uid, "btn_city")}, {"text": tr(uid, "btn_lang")}]], "resize_keyboard": True}


def cancel_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_cancel")}]], "resize_keyboard": True}


def nav_row(uid):
    return [{"text": tr(uid, "btn_back")}, {"text": tr(uid, "btn_cancel")}]


def back_kb(uid):
    return {"keyboard": [nav_row(uid)], "resize_keyboard": True}


def photo_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_done")}], nav_row(uid)], "resize_keyboard": True}


def skip_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_skip")}], nav_row(uid)], "resize_keyboard": True}


def to_info(uid, d):
    d["step"] = "info"
    return say(uid, "ask_info", kb=skip_kb(uid))


def land_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_loc"), "request_location": True}], nav_row(uid)],
            "resize_keyboard": True}


def phone_kb(uid):
    return {"keyboard": [[{"text": tr(uid, "btn_phone"), "request_contact": True}], nav_row(uid)],
            "resize_keyboard": True}


def say(uid, key, kb=None, **kw):
    p = {"chat_id": int(uid), "text": tr(uid, key, **kw), "disable_web_page_preview": True}
    if kb:
        p["reply_markup"] = kb
    return api("sendMessage", **p)


def share_url(link, text):
    """Telegram'ning kontaktlarni tanlash oynasini ochadigan havola (bir nechta chatni belgilash mumkin)."""
    return "https://t.me/share/url?url=" + quote(link, safe="") + "&text=" + quote(text, safe="")


def share_kb(uid, link):
    text = "Oldi sotdi — oldi-sotdi e'lonlari kanali / Канал объявлений Oldi sotdi"
    return {"inline_keyboard": [[{"text": tr(uid, "btn_share"), "url": share_url(link, text)}]]}


def upload_photo(chat, caption, markup=None):
    """Logotipni birinchi marta fayl sifatida yuboradi."""
    data = {"chat_id": str(chat), "caption": caption, "parse_mode": "HTML"}
    if markup:
        data["reply_markup"] = json.dumps(markup)
    try:
        with open(LOGO, "rb") as f:
            d = requests.post(TG + "sendPhoto", data=data, files={"photo": f}, timeout=90).json()
    except Exception as ex:
        print("logo yuborilmadi", ex)
        return None
    return d["result"] if d.get("ok") else None


def send_logo(chat, caption, markup=None):
    """Kanal logotipi + matn. file_id saqlanadi, keyingi safar fayl qayta yuklanmaydi. Muvaffaqiyatsiz bo'lsa None."""
    fid = S.get("logo_id")
    r = None
    if fid:
        p = {"chat_id": chat, "photo": fid, "caption": caption, "parse_mode": "HTML"}
        if markup:
            p["reply_markup"] = markup
        r = api("sendPhoto", **p)
    if not r:
        r = upload_photo(chat, caption, markup)
        if r and r.get("photo"):
            S["logo_id"] = r["photo"][-1]["file_id"]
    return r


GUIDE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guide.mp4")
GUIDE_CAP = ("🎬 <b>Qanday e'lon berish / Как подать объявление</b>\n"
             "1-2 daqiqa: nom → narx → manzil → foto/video → raqam (Telegram orqali).\n"
             "1–2 минуты: название → цена → адрес → фото/видео → номер (через Telegram).")


def upload_video(chat, caption):
    try:
        with open(GUIDE, "rb") as f:
            d = requests.post(TG + "sendVideo", data={"chat_id": str(chat), "caption": caption, "parse_mode": "HTML",
                                                      "supports_streaming": "true"}, files={"video": f}, timeout=180).json()
    except Exception as ex:
        print("qo'llanma yuborilmadi", ex)
        return None
    return d["result"] if d.get("ok") else None


def send_guide(uid):
    """Qo'llanma video: har bir foydalanuvchiga birinchi marta «E'lon berish» bosilganda. file_id saqlanadi."""
    u = user(uid)
    if u.get("guide_seen"):
        return
    u["guide_seen"] = True
    fid = S.get("guide_id")
    r = api("sendVideo", chat_id=int(uid), video=fid, caption=GUIDE_CAP, parse_mode="HTML") if fid else None
    if not r:
        r = upload_video(uid, GUIDE_CAP)
        if r and r.get("video"):
            S["guide_id"] = r["video"]["file_id"]


def send_invite(uid, link):
    """Do'stlarga bir yo'la forward qilish uchun tayyor taklif xabari (ssilka + matn)."""
    text = (f"🛍 <b>OLDI SOTDI</b> — oldi-sotdi e'lonlari kanali!\n✅ Sotib oling, soting, e'lon bering.\n\n"
            f"Канал объявлений: купля-продажа. Подписывайтесь 👇\n\n👉 {link}")
    if not send_logo(int(uid), text):  # logotip yuborilmasa, oddiy matn (havola ko'rinishi bilan)
        api("sendMessage", chat_id=int(uid), text=text, parse_mode="HTML",
            link_preview_options={"url": link, "prefer_large_media": True})


def all_labels(key):
    return {T["uz"][key], T["ru"][key]}


# ---------------------------------------------------------------- taklif (5 kishi)
def make_link(uid):
    u = user(uid)
    if not u["link"]:
        r = api("createChatInviteLink", chat_id=CHANNEL, name=f"u{uid}"[:32])
        if r and r.get("invite_link"):
            u["link"] = r["invite_link"]
            S["links"][u["link"]] = str(uid)
    return u["link"] or CHANNEL_LINK


def valid_invited(uid):
    ok = []
    for v in user(uid)["invited"]:
        r = api("getChatMember", chat_id=CHANNEL, user_id=int(v))
        if r and r.get("status") in ("member", "administrator", "creator"):
            ok.append(v)
    return ok


def avail_invited(uid):
    """Hali paketga sarflanmagan va kanalda qolgan taklif qilinganlar."""
    used = set(user(uid)["used_inv"])
    return [v for v in valid_invited(uid) if v not in used]


def slots_left(uid):
    u = user(uid)
    return max(0, PASS_ADS - u["pass_used"]) if time.time() < u["pass_until"] else 0


FREE_ACCESS = os.environ.get("FREE_ACCESS", "0") == "1"  # vaqtincha: hamma VIP kabi (taklif shart emas)


def is_vip(u):
    return bool(u.get("vip")) or FREE_ACCESS


def ensure_pass(uid):
    """E'lon berish mumkinmi? Faol paket bo'lsa ha. Yo'q bo'lsa, NEED ta yangi taklif qilingan bo'lsa yangi paket
    (PASS_HOURS soat, PASS_ADS ta e'lon) ochiladi. Admin uchun doim ochiq."""
    u = user(uid)
    if is_admin(uid) or slots_left(uid) > 0:
        return True
    if is_vip(u) and time.time() >= u["pass_until"]:  # tanishlar (VIP): taklifsiz, har 24 soatda yangi paket
        u["pass_until"] = time.time() + PASS_HOURS * 3600
        u["pass_used"] = 0
        u["unlocked"] = True
        flush_waiting(uid)
        return True
    av = avail_invited(uid)
    if len(av) < NEED:
        return False
    u["used_inv"] += av[:NEED]
    u["pass_until"] = time.time() + PASS_HOURS * 3600
    u["pass_used"] = 0
    u["unlocked"] = True
    say(uid, "unlocked", kb=menu_kb(uid), n=NEED, h=PASS_HOURS, m=PASS_ADS)
    flush_waiting(uid)
    return True


def flush_waiting(uid):
    """Paket ochilgach kutayotgan e'lonlarni (limit doirasida) adminga tasdiqlash uchun yuboradi."""
    n = 0
    for aid, ad in S["ads"].items():
        if ad["uid"] == str(uid) and ad["status"] == "waiting" and (is_admin(uid) or slots_left(uid) > 0):
            phone = FERNET.decrypt(ad["phone_enc"].encode()).decode()
            ad["status"] = "pending"
            if not is_admin(uid):
                user(uid)["pass_used"] += 1
            send_to_admin(aid, ad, phone, {"id": int(uid), "first_name": ad.get("fname") or "user",
                                           "username": ad.get("uname")})
            n += 1
    if n:
        say(uid, "sent", kb=menu_kb(uid))


def on_chat_member(cm):
    chat = cm.get("chat", {})
    if ("@" + (chat.get("username") or "")).lower() != CHANNEL.lower():
        return
    old, new = cm["old_chat_member"]["status"], cm["new_chat_member"]["status"]
    joined = cm["new_chat_member"]["user"]
    if new != "member" or old not in ("left", "kicked") or joined.get("is_bot"):
        return
    link = (cm.get("invite_link") or {}).get("invite_link")
    inviter = S["links"].get(link or "")
    if not inviter or inviter == str(joined["id"]):
        return
    # bir odam faqat bitta taklif qiluvchiga yoziladi (birinchi kirgan havolasi)
    if str(joined["id"]) in S["credited"]:
        return
    S["credited"][str(joined["id"])] = inviter
    u = user(inviter)
    if str(joined["id"]) not in u["invited"]:
        u["invited"].append(str(joined["id"]))
    if slots_left(inviter) > 0:  # faol paket bor: keyingi paket uchun yig'ilmoqda, bildirishnoma shart emas
        return
    if ensure_pass(inviter):
        return
    say(inviter, "progress", k=len(avail_invited(inviter)), n=NEED)


# ---------------------------------------------------------------- e'lon matni
def clean(s, n):
    return re.sub(r"\s+", " ", s).strip()[:n]


def build_caption(ad, phone=None, sold=False):
    emoji, _, _, tag = CATS[ad["cat"]]
    title = e(ad["title"])
    foot = ('👉 <a href="%s">🛍 <b>Oldi Sotdi — kanal</b></a>' % CHANNEL_LINK) if CHANNEL_LINK else "👉 🛍 <b>Oldi Sotdi — kanal</b>"
    if sold:
        return f"{T['uz']['sold_label']} / {T['ru']['sold_label']}\n\n{emoji} <s>{title}</s>\n💰 <s>{e(ad['price'])}</s>\n\n#{tag}\n\n{foot}"
    lines = [f"{emoji} <b>{title}</b>", "", f"💰 Narxi: {e(ad['price'])}"]
    svc = ad.get("svc") if ad["cat"] == "service" else None
    if svc in ("visit", "both"):
        lines.append("🚚 Uyga chiqib xizmat ko'rsatadi / Выезд к клиенту")
    if svc == "shop":
        lines.append("🏢 Ustaxona / ofisda / В мастерской (офисе)")
    rg = REGIONS.get(ad.get("reg"))
    if rg:
        lines.append(f"🗺 Hudud / Регион: {e(rg[0])}")
    if ad.get("addr"):
        lines.append(f"📍 Manzil: {e(ad['addr'])}")
    if ad.get("land"):
        lines.append(f"🧭 Mo'ljal: {e(ad['land'])}")
    if ad.get("loc"):
        lines.append(f'🗺 <a href="https://maps.google.com/?q={ad["loc"][0]},{ad["loc"][1]}">{T["uz"]["map_link"]}</a>')
    if ad.get("info"):
        lines.append(f"ℹ️ Qo'shimcha: {e(ad['info'])}")
    lines.append(f"📞 Tel: {e(phone)}")
    if ad.get("uname"):
        lines.append(f"✍️ Telegram: @{e(ad['uname'])}")
    lines += ["", f"#{tag}" + (f" #{rg[2]}" if rg else ""), "", foot]
    return "\n".join(lines)


def norm_phone(p):
    p = re.sub(r"[^\d+]", "", p or "")
    return p if p.startswith("+") else "+" + p


# ---------------------------------------------------------------- forma
def start_draft(uid):
    S["drafts"][str(uid)] = {"step": "title", "photos": []}
    say(uid, "ask_title", kb=back_kb(uid))


def cat_kb(uid, prefix="ct:"):
    lang = user(uid).get("lang") or "uz"
    idx = 1 if lang == "uz" else 2
    rows, row = [], []
    for k, v in CATS.items():
        row.append({"text": f"{v[0]} {v[idx]}", "callback_data": f"{prefix}{k}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


def reg_kb(uid, prefix="rg:"):
    idx = 0 if (user(uid).get("lang") or "uz") == "uz" else 1
    rows, row = [], []
    for k, v in REGIONS.items():
        row.append({"text": v[idx], "callback_data": f"{prefix}{k}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


def after_region(uid, d):
    """Viloyat tanlangach: manzil so'raladi (uyga chiqadigan xizmat bo'lsa — manzilsiz, to'g'ridan-to'g'ri foto/videoga)."""
    if d.get("svc") == "visit":
        d["addr"], d["land"] = "", ""
        return to_info(uid, d)
    d["step"] = "addr"
    say(uid, "ask_addr_shop" if d.get("cat") == "service" else "ask_addr", kb=back_kb(uid))


def live_url(ad):
    return f"{CHANNEL_LINK}/{ad['chan_ids'][0]}" if CHANNEL_LINK and ad.get("chan_ids") else None


def city_cat_kb(uid, reg):
    idx = 1 if (user(uid).get("lang") or "uz") == "uz" else 2
    cnt = {}
    for a in S["ads"].values():
        if a["status"] == "live" and a.get("reg") == reg:
            cnt[a["cat"]] = cnt.get(a["cat"], 0) + 1
    rows, row = [[{"text": f"{tr(uid, 'city_all')} ({sum(cnt.values())})", "callback_data": f"bc:{reg}:all"}]], []
    for k, v in CATS.items():
        row.append({"text": f"{v[0]} {v[idx]} ({cnt.get(k, 0)})", "callback_data": f"bc:{reg}:{k}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "⬅️", "callback_data": "bk"}])
    return {"inline_keyboard": rows}


def city_list(uid, reg, cat):
    ads = [a for a in S["ads"].values() if a["status"] == "live" and a.get("reg") == reg and (cat == "all" or a["cat"] == cat) and live_url(a)][-12:][::-1]
    if not ads:
        return say(uid, "city_empty")
    ridx = 0 if (user(uid).get("lang") or "uz") == "uz" else 1
    cidx = 1 if ridx == 0 else 2
    cname = tr(uid, "city_all") if cat == "all" else CATS[cat][cidx]
    rows = [[{"text": f"{CATS[a['cat']][0]} {a['title'][:30]} — {a['price'][:20]}", "url": live_url(a)}] for a in ads]
    api("sendMessage", chat_id=int(uid), text=tr(uid, "city_list", r=REGIONS[reg][ridx], c=cname),
        reply_markup={"inline_keyboard": rows})


def svc_kb(uid):
    return {"inline_keyboard": [[{"text": tr(uid, "svc_visit"), "callback_data": "sv:visit"}],
                                [{"text": tr(uid, "svc_shop"), "callback_data": "sv:shop"}],
                                [{"text": tr(uid, "svc_both"), "callback_data": "sv:both"}]]}


def cancel(uid):
    S["drafts"].pop(str(uid), None)
    say(uid, "cancelled", kb=menu_kb(uid))


def go_back(uid, d):
    """Formada bir qadam orqaga. Kiritilgan ma'lumotlar saqlanadi."""
    step = d["step"]
    svc = d.get("cat") == "service"

    def inline(key, kb):  # inline tugmali savol: avval pastdagi klaviaturani Orqaga/Bekor qilishga almashtiramiz
        api("sendMessage", chat_id=int(uid), text="⬅️", reply_markup=back_kb(uid))
        say(uid, key, kb=kb)

    if step == "title":
        return cancel(uid)
    if step == "cat":
        d["step"] = "title"
        return say(uid, "ask_title", kb=back_kb(uid))
    if step == "price":
        d["step"] = "cat"
        return inline("ask_cat", cat_kb(uid))
    if step == "svc":
        d["step"] = "price"
        return say(uid, "ask_price", kb=back_kb(uid))
    if step == "reg":
        if svc:
            d["step"] = "svc"
            return inline("ask_svc", svc_kb(uid))
        d["step"] = "price"
        return say(uid, "ask_price", kb=back_kb(uid))
    if step == "addr":
        d["step"] = "reg"
        return inline("ask_reg", reg_kb(uid))
    if step == "land":
        d["step"] = "addr"
        return say(uid, "ask_addr_shop" if svc else "ask_addr", kb=back_kb(uid))
    if step == "info":
        if d.get("svc") == "visit":
            d["step"] = "reg"
            return inline("ask_reg", reg_kb(uid))
        d["step"] = "land"
        d.pop("loc", None)
        return say(uid, "ask_land", kb=land_kb(uid))
    if step == "photos":
        return to_info(uid, d)
    if step == "phone":
        d["step"] = "photos"
        return say(uid, "ask_photo", kb=photo_kb(uid), m=MAX_PHOTOS)


def draft_message(uid, m):
    d = S["drafts"][str(uid)]
    step = d["step"]
    text = (m.get("text") or "").strip()
    if text in all_labels("btn_back"):
        return go_back(uid, d)
    if step == "land" and m.get("location"):  # mo'ljal o'rniga joylashuv
        d["land"] = ""
        d["loc"] = [round(m["location"]["latitude"], 6), round(m["location"]["longitude"], 6)]
        return to_info(uid, d)
    if step in ("title", "price", "addr", "land"):
        if not text:
            return say(uid, "text_only")
        limit = {"title": 80, "price": 40, "addr": 120, "land": 120}[step]
        if len(text) > limit:
            return say(uid, "too_long", m=limit)
        d[step] = clean(text, limit)
        if step == "title":
            d["step"] = "cat"
            return say(uid, "ask_cat", kb=cat_kb(uid))
        if step == "price":
            if d.get("cat") == "service":
                d["step"] = "svc"
                return say(uid, "ask_svc", kb=svc_kb(uid))
            d["step"] = "reg"
            return say(uid, "ask_reg", kb=reg_kb(uid))
        if step == "addr":
            d["step"] = "land"
            return say(uid, "ask_land", kb=land_kb(uid))
        return to_info(uid, d)
    if step == "info":
        if text in all_labels("btn_skip"):
            d["info"] = ""
        elif not text:
            return say(uid, "ask_info", kb=skip_kb(uid))
        elif len(text) > 300:
            return say(uid, "too_long", m=300)
        else:
            d["info"] = clean(text, 300)
        d["step"] = "photos"
        return say(uid, "ask_photo", kb=photo_kb(uid), m=MAX_PHOTOS)
    if step == "cat":
        return say(uid, "ask_cat", kb=cat_kb(uid))
    if step == "svc":
        return say(uid, "ask_svc", kb=svc_kb(uid))
    if step == "reg":
        return say(uid, "ask_reg", kb=reg_kb(uid))
    if step == "photos":
        if m.get("photo") or m.get("video"):
            if len(d["photos"]) < MAX_PHOTOS:
                d["photos"].append({"t": "photo", "f": m["photo"][-1]["file_id"]} if m.get("photo")
                                   else {"t": "video", "f": m["video"]["file_id"]})
            return say(uid, "photo_ok", k=len(d["photos"]), m=MAX_PHOTOS)
        if text in all_labels("btn_done"):
            d["step"] = "phone"
            say(uid, "ask_phone", kb=phone_kb(uid))
            if is_admin(uid):
                api("sendMessage", chat_id=uid, text="👑 Admin: boshqa odam nomidan bo'lsa — raqamni qo'lda yozing (masalan +998901234567).\nАдмин: если подаёте за другого — напишите номер вручную.")
            return
        return say(uid, "ask_photo", kb=photo_kb(uid), m=MAX_PHOTOS)
    if step == "phone":
        c = m.get("contact")
        digits = re.sub(r"\D", "", text)
        if is_admin(uid) and not c and len(digits) >= 9:  # admin: raqamni qo'lda yozadi — boshqa odamning e'loni, admin @username'i ko'rsatilmaydi
            ph = "+" + (digits if len(digits) > 9 else "998" + digits)
            m2 = dict(m); m2["from"] = {**m["from"], "username": ""}
            return submit_ad(uid, m2, ph)
        if not c or str(c.get("user_id")) != str(m["from"]["id"]):
            return say(uid, "bad_contact", kb=phone_kb(uid))
        return submit_ad(uid, m, norm_phone(c["phone_number"]))


def submit_ad(uid, m, phone):
    now = time.time()
    waiting = [1 for a in S["ads"].values() if a["uid"] == str(uid) and a["status"] == "waiting"]
    if not is_admin(uid) and len(waiting) >= PASS_ADS:
        S["drafts"].pop(str(uid), None)
        return say(uid, "limit", kb=menu_kb(uid), n=PASS_ADS)
    d = S["drafts"].pop(str(uid))
    aid = str(S["next_id"])
    S["next_id"] += 1
    ad = {"uid": str(uid), "uname": (m["from"].get("username") or ""), "title": d["title"], "cat": d["cat"], "price": d["price"],
          "reg": d.get("reg"), "addr": d.get("addr", ""), "land": d.get("land", ""), "loc": d.get("loc"), "info": d.get("info", ""), "svc": d.get("svc"), "photos": d["photos"], "status": "waiting", "ts": int(now),
          "fname": m["from"].get("first_name") or "",
          "phone_enc": FERNET.encrypt(phone.encode()).decode(), "chan_ids": [], "group": None}
    S["ads"][aid] = ad
    ok = ensure_pass(uid)  # (paket shu yerda ochilsa, flush_waiting e'lonni allaqachon yuborgan bo'ladi)
    if ad["status"] == "pending":
        pass
    elif ok:
        ad["status"] = "pending"
        if not is_admin(uid):
            user(uid)["pass_used"] += 1
        say(uid, "sent", kb=menu_kb(uid))
        send_to_admin(aid, ad, phone, m["from"])
    else:  # paket yo'q: e'lon saqlanadi, NEED ta yangi odam qo'shilgach adminga ketadi
        lk = make_link(uid)
        say(uid, "saved_waiting", kb=menu_kb(uid), n=NEED, k=len(avail_invited(uid)), link=lk)  # menyuni qaytaradi
        send_invite(uid, lk)


def send_media(chat, items, caption=None, markup=None):
    """Bitta fayl bo'lsa sendPhoto/sendVideo, bir nechta bo'lsa albom. Xabar id'lari ro'yxatini qaytaradi."""
    kw = {"caption": caption, "parse_mode": "HTML"} if caption else {}
    if not items:  # rasmsiz e'lon: oddiy matnli post
        if not caption:
            return []
        r = api("sendMessage", chat_id=chat, text=caption, parse_mode="HTML", disable_web_page_preview=True,
                **({"reply_markup": markup} if markup else {}))
        return [r["message_id"]] if r else []
    if len(items) == 1:
        x = items[0]
        if markup:  # tugma faqat bitta fayldan iborat postga qo'yiladi (albomga Telegram ruxsat bermaydi)
            kw["reply_markup"] = markup
        r = api("sendPhoto" if x["t"] == "photo" else "sendVideo", chat_id=chat, **{x["t"]: x["f"]}, **kw)
        return [r["message_id"]] if r else []
    media = [{"type": x["t"], "media": x["f"]} for x in items]
    media[0].update(kw)
    r = api("sendMediaGroup", chat_id=chat, media=media)
    return [x["message_id"] for x in r] if r else []


def send_to_admin(aid, ad, phone, frm):
    adm = S.get("admin")
    if not adm:
        print("admin topilmadi")
        return
    send_media(int(adm), ad["photos"])
    body = f"🆕 Новое объявление #{aid}\n\n{build_caption(ad, phone)}"
    api("sendMessage", chat_id=int(adm), text=body, parse_mode="HTML", disable_web_page_preview=True,
        reply_markup={"inline_keyboard": [[{"text": "✅ Одобрить", "callback_data": f"ap:{aid}"},
                                            {"text": "❌ Отклонить", "callback_data": f"rj:{aid}"}]]})



# ---------------------------------------------------------------- admin: video + tavsif -> kanalga tugma
def admin_caption(text):
    """Admin matnini kanal uchun chiroyli qiladi: birinchi qator qalin, oxirida kanalga havola."""
    lines = [l.rstrip() for l in (text or "").strip().splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return ""
    foot = ('👉 <a href="%s">🛍 <b>Oldi Sotdi — kanal</b></a>' % CHANNEL_LINK) if CHANNEL_LINK else "👉 🛍 <b>Oldi Sotdi — kanal</b>"
    body = [f"🔥 <b>{e(lines[0].strip())}</b>"] + [e(l) for l in lines[1:]]
    return "\n".join(body).strip() + "\n\n" + foot


APOST_KB = {"inline_keyboard": [[{"text": "📢 Kanalga yuborish", "callback_data": "cs:go"}],
                                [{"text": "❌ Bekor qilish", "callback_data": "cs:no"}]]}


def apost_preview(uid):
    ap = S["apost"].get(uid)
    cap = admin_caption(ap["text"])
    if len(cap) > 1024:
        return api("sendMessage", chat_id=int(uid), text=f"⚠️ Текст слишком длинный для подписи ({len(cap)} > 1024). Сократите описание и отправьте видео заново.")
    ap["cap"] = cap
    api("sendMessage", chat_id=int(uid), text="👀 Так пост будет выглядеть в канале:")
    send_media(int(uid), ap["items"], cap, APOST_KB if len(ap["items"]) == 1 else None)


# ---------------------------------------------------------------- admin: tasdiqlash / rad etish
def publish(aid):
    ad = S["ads"].get(aid)
    if not ad or ad["status"] != "pending":
        return False
    phone = FERNET.decrypt(ad["phone_enc"].encode()).decode()
    cap = build_caption(ad, phone)
    ids = send_media(CHANNEL, ad["photos"], cap, SELL_MARKUP)
    if not ids:
        return False
    ad["chan_ids"] = ids
    ad["status"] = "live"
    # telefon shifrlangan holda saqlanadi (e'lonni tahrirlash uchun); sotildi/o'chirilganda butunlay o'chadi
    if CHANNEL.startswith("@"):
        url = f"{CHANNEL_LINK}/{ids[0]}"
        say(ad["uid"], "approved", url=url)
    return True


def reject(aid, reason):
    ad = S["ads"].get(aid)
    if not ad or ad["status"] != "pending":
        return
    ad["status"] = "rejected"
    ad.pop("phone_enc", None)
    if not is_admin(ad["uid"]):  # rad etilgan e'lon paketdan hisoblanmaydi
        u = user(ad["uid"])
        u["pass_used"] = max(0, u["pass_used"] - 1)
    say(ad["uid"], "rejected", reason=reason or "-")


def edit_post(ad, chat, mid, cap, markup=None):
    """Rasmli postda — izoh, rasmsiz (matnli) postda — matnni tahrirlaydi."""
    kw = {"reply_markup": markup} if markup is not None else {}
    if ad.get("photos"):
        return api("editMessageCaption", chat_id=chat, message_id=mid, caption=cap, parse_mode="HTML", **kw)
    return api("editMessageText", chat_id=chat, message_id=mid, text=cap, parse_mode="HTML", disable_web_page_preview=True, **kw)


def mark_sold(aid, uid):
    ad = S["ads"].get(aid)
    if not ad or ad["uid"] != str(uid) or ad["status"] != "live":
        return False
    cap = build_caption(ad, sold=True)
    edit_post(ad, CHANNEL, ad["chan_ids"][0], cap, SELL_MARKUP if len(ad["chan_ids"]) == 1 else {"inline_keyboard": []})
    g = ad.get("group")  # muhokama guruhidagi nusxa (imkon bo'lsa)
    if g:
        edit_post(ad, g["chat"], g["msg"], cap)
    ad["status"] = "sold"
    ad.pop("phone_enc", None)
    return True


def on_callback(cb):
    uid = str(cb["from"]["id"])
    data = cb.get("data") or ""
    msg = cb.get("message") or {}
    api("answerCallbackQuery", callback_query_id=cb["id"])
    if data.startswith("lg:"):
        user(uid)["lang"] = data[3:] if data[3:] in T else "uz"
        say(uid, "lang_set", kb=menu_kb(uid))
        say(uid, "welcome", kb=menu_kb(uid))
    elif data.startswith("ct:"):
        d = S["drafts"].get(uid)
        if d and d["step"] == "cat" and data[3:] in CATS:
            d["cat"] = data[3:]
            d["step"] = "price"
            if data[3:] != "service":
                d.pop("svc", None)
            say(uid, "ask_price", kb=back_kb(uid))
    elif data.startswith("sv:"):
        d = S["drafts"].get(uid)
        if d and d["step"] == "svc" and data[3:] in ("visit", "shop", "both"):
            d["svc"] = data[3:]
            d["step"] = "reg"
            say(uid, "ask_reg", kb=reg_kb(uid))
    elif data.startswith("rg:"):
        d = S["drafts"].get(uid)
        if d and d["step"] == "reg" and data[3:] in REGIONS:
            d["reg"] = data[3:]
            after_region(uid, d)
    elif data.startswith("er:"):
        _, aid, reg = data.split(":")
        if own_ad(uid, aid) and reg in REGIONS:
            apply_edit(aid, "reg", reg)
            say(uid, "edit_done", kb=menu_kb(uid))
    elif data.startswith("br:"):
        if data[3:] in REGIONS:
            api("sendMessage", chat_id=int(uid), text=tr(uid, "city_cat", r=REGIONS[data[3:]][0 if (user(uid).get("lang") or "uz") == "uz" else 1]),
                reply_markup=city_cat_kb(uid, data[3:]))
    elif data.startswith("bc:"):
        _, reg, cat = data.split(":")
        if reg in REGIONS and (cat == "all" or cat in CATS):
            city_list(uid, reg, cat)
    elif data == "bk":
        api("sendMessage", chat_id=int(uid), text=tr(uid, "city_pick"), reply_markup=reg_kb(uid, "br:"))
    elif data.startswith("cs:") and is_admin(uid):
        ap = S["apost"].get(uid)
        if data == "cs:no" or not ap:
            S["apost"].pop(uid, None)
            return api("sendMessage", chat_id=int(uid), text="❌ Отменено.")
        ids = send_media(CHANNEL, ap["items"], ap.get("cap") or None, SELL_MARKUP)
        S["apost"].pop(uid, None)
        if ids:
            url = f"{CHANNEL_LINK}/{ids[0]}" if CHANNEL_LINK else ""
            api("sendMessage", chat_id=int(uid), text="✅ Опубликовано в канале." + (f"\n{url}" if url else ""), disable_web_page_preview=True)
        else:
            api("sendMessage", chat_id=int(uid), text="⚠️ Не удалось опубликовать (проверьте права бота в канале).")
    elif data.startswith("ap:") and is_admin(uid):
        ok = publish(data[3:])
        api("editMessageReplyMarkup", chat_id=msg["chat"]["id"], message_id=msg["message_id"],
            reply_markup={"inline_keyboard": [[{"text": "✅ Опубликовано" if ok else "⚠️ Не удалось / уже обработано", "callback_data": "noop"}]]})
    elif data.startswith("rj:") and is_admin(uid):
        ad = S["ads"].get(data[3:])
        if ad and ad["status"] == "pending":
            S["admin_wait"] = data[3:]
            api("sendMessage", chat_id=int(uid), text="Укажите причину отказа одним сообщением (или отправьте «-»):")
            api("editMessageReplyMarkup", chat_id=msg["chat"]["id"], message_id=msg["message_id"],
                reply_markup={"inline_keyboard": [[{"text": "❌ Отклоняется…", "callback_data": "noop"}]]})
    elif data.startswith("ed:"):
        aid = data[3:]
        if own_ad(uid, aid):
            rows = [[{"text": tr(uid, "f_title"), "callback_data": f"ef:{aid}:title"},
                     {"text": tr(uid, "f_price"), "callback_data": f"ef:{aid}:price"}],
                    [{"text": tr(uid, "f_addr"), "callback_data": f"ef:{aid}:addr"},
                     {"text": tr(uid, "f_land"), "callback_data": f"ef:{aid}:land"}],
                    [{"text": tr(uid, "f_cat"), "callback_data": f"ef:{aid}:cat"},
                     {"text": tr(uid, "f_reg"), "callback_data": f"ef:{aid}:reg"}]]
            say(uid, "edit_pick", kb={"inline_keyboard": rows})
    elif data.startswith("ef:"):
        _, aid, field = data.split(":")
        if own_ad(uid, aid):
            if field == "cat":
                say(uid, "ask_cat", kb=cat_kb(uid, f"ec:{aid}:"))
            elif field == "reg":
                say(uid, "ask_reg", kb=reg_kb(uid, f"er:{aid}:"))
            elif field in EDIT_LIMITS:
                S["edit"][uid] = {"ad": aid, "field": field}
                say(uid, "edit_ask", kb=cancel_kb(uid))
    elif data.startswith("ec:"):
        _, aid, cat = data.split(":")
        if own_ad(uid, aid) and cat in CATS:
            apply_edit(aid, "cat", cat)
            say(uid, "edit_done", kb=menu_kb(uid))
    elif data.startswith("dl:"):
        aid = data[3:]
        ad = S["ads"].get(aid)
        if delete_ad(aid, uid):
            say(ad["uid"], "deleted", kb=menu_kb(ad["uid"]))
    elif data.startswith("sd:"):
        if mark_sold(data[3:], uid):
            say(uid, "sold_ok", kb=menu_kb(uid))


# ---------------------------------------------------------------- xabarlar
def show_my(uid):
    mine = [(i, a) for i, a in S["ads"].items() if a["uid"] == str(uid) and a["status"] in ("live", "pending", "waiting")][-10:]
    if not mine:
        return say(uid, "my_empty", kb=menu_kb(uid))
    lines, rows = [], []
    for n, (i, a) in enumerate(mine, 1):
        lines.append(f"{n}. {tr(uid, 'st_' + a['status'])} — {e(a['title'][:40])}")
        r = [{"text": f"{n} ✏️", "callback_data": f"ed:{i}"}]
        if a["status"] == "live":
            r.append({"text": f"{n} ✅ {tr(uid, 'sold_short')}", "callback_data": f"sd:{i}"})
        r.append({"text": f"{n} 🗑", "callback_data": f"dl:{i}"})
        rows.append(r)
    api("sendMessage", chat_id=int(uid), text=tr(uid, "my_title") + "\n\n" + "\n".join(lines), parse_mode="HTML",
        reply_markup={"inline_keyboard": rows})


# ---------------------------------------------------------------- tahrirlash / o'chirish
EDIT_LIMITS = {"title": 80, "price": 40, "addr": 120, "land": 120}


def own_ad(uid, aid, statuses=("live", "pending", "waiting")):
    ad = S["ads"].get(aid)
    return ad if ad and ad["uid"] == str(uid) and ad["status"] in statuses else None


def ad_phone(ad):
    return FERNET.decrypt(ad["phone_enc"].encode()).decode() if ad.get("phone_enc") else ""


def refresh_live(aid):
    ad = S["ads"][aid]
    cap = build_caption(ad, ad_phone(ad))
    edit_post(ad, CHANNEL, ad["chan_ids"][0], cap, SELL_MARKUP if len(ad["chan_ids"]) == 1 else None)
    g = ad.get("group")
    if g:
        edit_post(ad, g["chat"], g["msg"], cap)


def apply_edit(aid, field, value):
    ad = S["ads"][aid]
    ad[field] = value
    frm = {"id": int(ad["uid"]), "first_name": ad.get("fname") or "user", "username": ad.get("uname")}
    if ad["status"] == "live":
        refresh_live(aid)
        adm = S.get("admin")
        if adm:
            api("sendMessage", chat_id=int(adm), parse_mode="HTML", disable_web_page_preview=True,
                text=f"✏️ Объявление #{aid} изменено продавцом (в канале уже обновлено):\n\n{build_caption(ad, ad_phone(ad))}",
                reply_markup={"inline_keyboard": [[{"text": "🗑 Удалить пост", "callback_data": f"dl:{aid}"}]]})
    elif ad["status"] == "pending":  # admin eski xabarni ko'rgan bo'lishi mumkin: yangilangan nusxani yuboramiz
        send_to_admin(aid, ad, ad_phone(ad), frm)


def delete_ad(aid, uid):
    ad = S["ads"].get(aid)
    if not ad or ad["status"] not in ("live", "pending", "waiting"):
        return False
    if not (is_admin(uid) or ad["uid"] == str(uid)):
        return False
    if ad["status"] == "live":
        for mid in ad.get("chan_ids", []):
            api("deleteMessage", chat_id=CHANNEL, message_id=mid)
        g = ad.get("group")
        if g:
            api("deleteMessage", chat_id=g["chat"], message_id=g["msg"])
    ad["status"] = "deleted"
    ad.pop("phone_enc", None)
    return True


def on_message(m):
    chat = m.get("chat", {})
    if chat.get("type") != "private":
        # muhokama guruhidagi avtomatik nusxani eslab qolamiz (sotildi bo'lsa tahrirlash uchun)
        if m.get("is_automatic_forward") and m.get("forward_from_message_id"):
            for ad in S["ads"].values():
                if ad.get("chan_ids") and ad["chan_ids"][0] == m["forward_from_message_id"]:
                    ad["group"] = {"chat": chat["id"], "msg": m["message_id"]}
        return
    uid = str(m["from"]["id"])
    text = (m.get("text") or "").strip()
    if text.startswith("/"):  # "/welcome@bot", "/Welcome " -> "/welcome"
        head, _, rest = text.partition(" ")
        text = (head.split("@")[0].lower() + (" " + rest.strip() if rest.strip() else "")).strip()
    u = user(uid)
    u["uname"] = m["from"].get("username") or ""
    u["fname"] = m["from"].get("first_name") or ""
    if text.startswith("/start v_"):  # bir martalik VIP havola (tanishlar uchun)
        code = text[len("/start v_"):].strip()
        if S["vip_codes"].pop(code, None) and not is_admin(uid):
            u["vip"] = True
            api("sendMessage", chat_id=int(uid),
                text="✅ Sizga taklifsiz e'lon berish ochildi / Вам открыт доступ к подаче объявлений без приглашений.")
            if S.get("admin"):
                who = f"{u['fname']} (@{u['uname']})" if u["uname"] else u["fname"]
                api("sendMessage", chat_id=int(S["admin"]), text=f"✅ {who} [id {uid}] получил доступ без приглашений.")
    if is_admin(uid) and text == "/vip":
        code = base64.urlsafe_b64encode(os.urandom(6)).decode().rstrip("=").replace("-", "x").replace("_", "y")
        S["vip_codes"][code] = True
        return api("sendMessage", chat_id=int(uid), disable_web_page_preview=True,
                   text=f"🎟 Одноразовая ссылка для знакомого (без приглашений, до {PASS_ADS} объявлений в сутки). "
                        f"Перешлите её человеку, сработает у первого, кто откроет:\n\nhttps://t.me/{BOT_USER}?start=v_{code}")
    if is_admin(uid) and text == "/vips":
        vs = [(i, x) for i, x in S["users"].items() if x.get("vip")]
        lines = [f"{x.get('fname') or '-'} {('@' + x['uname']) if x.get('uname') else ''} — id {i}" for i, x in vs]
        return api("sendMessage", chat_id=int(uid), text=("Список:\n" + "\n".join(lines) + "\n\nУбрать: /unvip ID") if vs else "Список пуст.")
    if is_admin(uid) and text.startswith("/unvip"):
        tid = text[len("/unvip"):].strip()
        if tid in S["users"]:
            S["users"][tid]["vip"] = False
            return api("sendMessage", chat_id=int(uid), text=f"✅ Доступ без приглашений для id {tid} отключён.")
        return api("sendMessage", chat_id=int(uid), text="Не нашёл такой id. Список: /vips")
    if text.startswith("/start"):
        if not u["lang"]:
            return api("sendMessage", chat_id=int(uid), text=T["uz"]["lang_prompt"],
                       reply_markup={"inline_keyboard": [[{"text": "🇺🇿 O'zbekcha", "callback_data": "lg:uz"},
                                                           {"text": "🇷🇺 Русский", "callback_data": "lg:ru"}]]})
        S["drafts"].pop(uid, None)
        return say(uid, "welcome", kb=menu_kb(uid))
    if is_admin(uid) and text == "/welcome":
        return post_welcome(uid)
    # admin rad etish sababini yozmoqda
    if is_admin(uid) and S.get("admin_wait") and text:
        aid, S["admin_wait"] = S["admin_wait"], None
        reject(aid, None if text == "-" else text)
        return api("sendMessage", chat_id=int(uid), text=f"❌ Объявление #{aid} отклонено.")
    if not u["lang"]:
        return api("sendMessage", chat_id=int(uid), text=T["uz"]["lang_prompt"],
                   reply_markup={"inline_keyboard": [[{"text": "🇺🇿 O'zbekcha", "callback_data": "lg:uz"},
                                                       {"text": "🇷🇺 Русский", "callback_data": "lg:ru"}]]})
    if text in all_labels("btn_cancel") or text == "/cancel":
        S["edit"].pop(uid, None)
        return cancel(uid)
    if uid in S["edit"]:
        ed = S["edit"][uid]
        if not text:
            return say(uid, "text_only")
        if len(text) > EDIT_LIMITS[ed["field"]]:
            return say(uid, "too_long", m=EDIT_LIMITS[ed["field"]])
        S["edit"].pop(uid)
        if own_ad(uid, ed["ad"]):
            apply_edit(ed["ad"], ed["field"], clean(text, EDIT_LIMITS[ed["field"]]))
            say(uid, "edit_done", kb=menu_kb(uid))
        return
    if uid in S["drafts"]:
        return draft_message(uid, m)
    if is_admin(uid) and (m.get("video") or m.get("photo") or m.get("animation")):
        # admin video/rasm + tavsif yuboradi -> "Kanalga yuborish" tugmasi bilan ko'rib chiqish
        it = ({"t": "video", "f": m["video"]["file_id"]} if m.get("video")
              else {"t": "photo", "f": m["photo"][-1]["file_id"]} if m.get("photo")
              else {"t": "video", "f": m["animation"]["file_id"]})
        S["apost"][uid] = {"items": [it], "text": (m.get("caption") or "").strip()}
        if S["apost"][uid]["text"]:
            return apost_preview(uid)
        return api("sendMessage", chat_id=int(uid), text="✍️ Теперь отправьте описание одним сообщением (первая строка будет заголовком).")
    if is_admin(uid) and uid in S["apost"] and not S["apost"][uid]["text"] and text and text not in all_labels("btn_new"):
        S["apost"][uid]["text"] = text
        return apost_preview(uid)
    if text in all_labels("btn_new"):
        send_guide(uid)
        if not ensure_pass(uid):
            if is_vip(u) and time.time() < u["pass_until"]:  # VIP, limit tugagan: forma boshlanmaydi
                return say(uid, "vip_wait", kb=menu_kb(uid), n=PASS_HOURS, m=PASS_ADS)
            say(uid, "warn", n=NEED, h=PASS_HOURS, m=PASS_ADS, k=len(avail_invited(uid)))
        return start_draft(uid)
    if text in all_labels("btn_city"):
        return say(uid, "city_pick", kb=reg_kb(uid, "br:"))
    if text in all_labels("btn_my"):
        return show_my(uid)
    if text in all_labels("btn_link"):
        lk = make_link(uid)
        say(uid, "link_msg", kb=share_kb(uid, lk), link=lk, k=len(avail_invited(uid)), n=NEED)
        return send_invite(uid, lk)
    if text in all_labels("btn_lang"):
        u["lang"] = None
        return api("sendMessage", chat_id=int(uid), text=T["uz"]["lang_prompt"],
                   reply_markup={"inline_keyboard": [[{"text": "🇺🇿 O'zbekcha", "callback_data": "lg:uz"},
                                                       {"text": "🇷🇺 Русский", "callback_data": "lg:ru"}]]})
    say(uid, "welcome", kb=menu_kb(uid))


def post_welcome(uid):
    """Kanalga tanishuv posti (tugma bilan) joylab, qadab qo'yadi. Faqat admin: /welcome"""
    me = api("getMe") or {}
    bot_url = "https://t.me/" + (me.get("username") or "Oldisotdichennel_bot")
    # Qadalgan xabar tepada faqat birinchi qatorni ko'rsatadi, shuning uchun chaqiriq birinchi qatorda
    text = ("👇 <b>E'lon berish uchun shu yerni bosing / Подать объявление — нажмите кнопку</b>\n\n"
            "🛍 <b>OLDI SOTDI</b> — oldi-sotdi e'lonlari kanali\n"
            "📝 Pastdagi «E'lon berish» tugmasini bosing va botda formani to'ldiring.\n"
            "➡️ <a href=\"%s\">Oldi sotdi kanali — obuna bo'ling / Подписаться</a>\n\n"
            "📝 Нажмите кнопку «Подать объявление» ниже и заполните форму в боте." % (CHANNEL_LINK or ""))
    markup = {"inline_keyboard": [[{"text": "➕ E'lon berish / Подать объявление", "url": bot_url}]]}
    r = send_logo(CHANNEL, text, markup) or api("sendMessage", chat_id=CHANNEL, text=text, parse_mode="HTML",
                                                disable_web_page_preview=True, reply_markup=markup)
    if r and r.get("message_id"):
        api("pinChatMessage", chat_id=CHANNEL, message_id=r["message_id"], disable_notification=True)
        api("sendMessage", chat_id=int(uid), text="✅ Приветственный пост опубликован и закреплён в канале.")
    else:
        api("sendMessage", chat_id=int(uid), text="⚠️ Не удалось опубликовать пост в канале (проверьте права бота).")


def handle(upd):
    if "message" in upd:
        on_message(upd["message"])
    elif "callback_query" in upd:
        on_callback(upd["callback_query"])
    elif "chat_member" in upd:
        on_chat_member(upd["chat_member"])


def main():
    api("deleteWebhook")
    ensure_admin()
    save()
    print("Oldi sotdi bot ishga tushdi. Admin:", S.get("admin"))
    end = time.time() + RUN_SECONDS
    while time.time() < end:
        wait = int(min(25, max(1, end - time.time())))
        ups = api("getUpdates", offset=S["offset"], timeout=wait,
                  allowed_updates=["message", "callback_query", "chat_member"])
        if ups is None:
            time.sleep(3)
            continue
        for upd in ups:
            try:
                handle(upd)
            except Exception as ex:
                print("xato:", ex)
            S["offset"] = upd["update_id"] + 1
        if ups:
            save()
    save()


if __name__ == "__main__":
    main()
