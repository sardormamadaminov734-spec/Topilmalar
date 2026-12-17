from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

TOKEN = "9072693513:AAEe394FRGHgrxB9IxrIDkPp6kjyC60xhkg"

# foydalanuvchi qaysi turdagi e'lon beryapti: user_id -> "yoqotdim" | "topdim"
KUTISH_HOLATI = {}

# e'lonlar: [{"id": 1, "tur": "topdim", "muallif_id": 123, "muallif_ism": "Ali", "photo_id": "...", "izoh": "Ko'k kalkulyator, 2-qavat", "yakunlangan": False}]
ELONLAR = []
KEYINGI_ID = 1

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Topilmalar byurosi botiga xush kelibsiz!\n"
        "Buyruqlar:\n"
        "/yoqotdim — yo‘qolgan buyum e’loni\n"
        "/topdim — topilgan buyum e’loni\n"
        "/qidir <so‘z> — e’lon qidirish (masalan: /qidir kalkulyator)"
    )

async def yoqotdim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    KUTISH_HOLATI[uid] = "yoqotdim"
    await update.message.reply_text("Buyum rasmini (va izoh/joyini) yuboring:")

async def topdim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    KUTISH_HOLATI[uid] = "topdim"
    await update.message.reply_text("Buyum rasmini (va izoh/joyini) yuboring:")

async def rasm_qabul(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global KEYINGI_ID
    uid = update.effective_user.id
    tur = KUTISH_HOLATI.get(uid)

    if not tur:
        await update.message.reply_text(
            "E’lon berish uchun avval /yoqotdim yoki /topdim buyrug‘ini bosing."
        )
        return

    rasm = update.message.photo[-1]
    izoh = (update.message.caption or "Izoh ko‘rsatilmagan").strip()
    ism = update.effective_user.first_name or "Foydalanuvchi"

    e_id = KEYINGI_ID
    KEYINGI_ID += 1
    ELONLAR.append(
        {
            "id": e_id,
            "tur": tur,
            "muallif_id": uid,
            "muallif_ism": ism,
            "photo_id": rasm.file_id,
            "izoh": izoh,
            "yakunlangan": False,
        }
    )
    del KUTISH_HOLATI[uid]

    await update.message.reply_text("E’lon qabul qilindi va ro‘yxatga qo‘shildi.")

async def qidir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kalit = " ".join(context.args).strip().lower()
    if not kalit:
        await update.message.reply_text("Kalit so‘z yozing. Masalan: /qidir kalkulyator")
        return

    mos = [
        e for e in ELONLAR
        if not e["yakunlangan"] and kalit in e["izoh"].lower()
    ]

    if not mos:
        await update.message.reply_text(f"«{kalit}» bo‘yicha faol e’lon topilmadi.")
        return

    await update.message.reply_text(f"{len(mos)} ta e’lon topildi:")

    for e in mos:
        tugma = InlineKeyboardMarkup([
            [InlineKeyboardButton("Bu meniki", callback_data=f"mine_{e['id']}")]
        ])
        matn = f"{e['izoh']}"
        await update.message.reply_photo(
            photo=e["photo_id"],
            caption=matn,
            reply_markup=tugma,
        )

async def bu_meniki(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    e_id = int(query.data.split("_", 1)[1])
    sorovchi = query.from_user

    topilgan = next((e for e in ELONLAR if e["id"] == e_id), None)
    if not topilgan:
        await query.edit_message_caption("Bu e’lon topilmadi.")
        return

    if topilgan["yakunlangan"]:
        await query.edit_message_caption(f"{topilgan['izoh']}\n(Bu buyum egasiga qaytarilgan.)")
        return

    topilgan["yakunlangan"] = True
    sorovchi_manzil = f"@{sorovchi.username}" if sorovchi.username else sorovchi.first_name

    try:
        await context.bot.send_message(
            chat_id=topilgan["muallif_id"],
            text=(
                f"E’loningiz bo‘yicha murojaat!\n"
                f"Buyum: {topilgan['izoh']}\n"
                f"Murojaat qiluvchi: {sorovchi.first_name} ({sorovchi_manzil})"
            ),
        )
    except Exception:
        pass

    await query.edit_message_caption(
        f"{topilgan['izoh']}\n\n«Bu meniki» bosildi — e’lon muallifiga xabar yuborildi."
    )

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("yoqotdim", yoqotdim))
app.add_handler(CommandHandler("topdim", topdim))
app.add_handler(CommandHandler("qidir", qidir))
app.add_handler(CallbackQueryHandler(bu_meniki, pattern="^mine_"))
app.add_handler(MessageHandler(filters.PHOTO, rasm_qabul))

print("Topilmalar byurosi boti ishga tushdi...")
app.run_polling()