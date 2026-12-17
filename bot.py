import logging
import os
import re

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# =========================================================
# SOZLAMALAR
# =========================================================

BOT_TOKEN = ("9229178967:AAG1uKIWjU5E25h4seBh5wrbuOnugwx9ofM")

# Admin Telegram ID
ADMIN_ID = 5678658939

# NON NARXLARI
PRICE_SHIRMOY_KATTA = 5000
PRICE_SHIRMOY_KICHIK = 3000
PRICE_UY_NON_KATTA = 5000

# ODDIY YETKAZIB BERISH NARXI
DELIVERY_PRICE = 10000

# 100 TA VA UNDAN KO'P BO'LSA YETKAZIB BERISH BEPUL
FREE_DELIVERY_MIN = 100

# NON YOPILAYOTGAN JOY LOKATSIYASI (O'ZINGIZNING KOORDINATALARNI KIRITING)
BAKERY_LAT = 41.311081
BAKERY_LON = 69.240562
BAKERY_ADDRESS = "📍 Non do'koni manzili: Markaziy ko'cha, 12-uy"

# =========================================================
# HOLATLAR
# =========================================================

(
    NON_TURI,
    OLCHAM,
    MIQDOR,
    YETKAZIB,
    ISM,
    TELEFON,
    LOKATSIYA,
    TASDIQLASH,
) = range(8)


def format_sum(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


# =========================================================
# /ID BUYRUG'I
# =========================================================

async def get_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(
        f"🆔 Sizning Telegram ID'ingiz:\n\n`{user_id}`",
        parse_mode="Markdown",
    )


# =========================================================
# START BUYRUG'I
# =========================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    keyboard = [
        ["🍞 Shirmoy non"],
        ["🫓 Uy noni"],
    ]

    await update.message.reply_text(
        "🥖 Assalomu alaykum!\n\n"
        "Non buyurtma berish uchun non turini tanlang:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )

    return NON_TURI


# =========================================================
# NON TURI TANLASH
# =========================================================

async def non_turi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🍞 Shirmoy non":
        context.user_data["non_turi"] = "Shirmoy non"

        keyboard = [
            ["Katta", "Kichik"],
            ["⬅️ Orqaga"],
        ]

        await update.message.reply_text(
            "🍞 Shirmoy non o'lchamini tanlang:",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return OLCHAM

    elif text == "🫓 Uy noni":
        context.user_data["non_turi"] = "Uy noni"
        context.user_data["olcham"] = "Katta"
        context.user_data["narx"] = PRICE_UY_NON_KATTA

        keyboard = [["⬅️ Orqaga"]]

        await update.message.reply_text(
            "🫓 Uy noni tanlandi.\n\n"
            "🔢 Nechta dona kerak?\n"
            "Masalan: 20",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return MIQDOR

    await update.message.reply_text("❌ Iltimos, tugmalardan birini tanlang.")
    return NON_TURI


# =========================================================
# O'LCHAM TANLASH
# =========================================================

async def olcham(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "⬅️ Orqaga":
        return await start(update, context)
    if text == "Katta":
        context.user_data["olcham"] = "Katta"
        context.user_data["narx"] = PRICE_SHIRMOY_KATTA
    elif text == "Kichik":
        context.user_data["olcham"] = "Kichik"
        context.user_data["narx"] = PRICE_SHIRMOY_KICHIK
    else:
        await update.message.reply_text("❌ Katta yoki Kichikni tanlang.")
        return OLCHAM

    keyboard = [["⬅️ Orqaga"]]

    await update.message.reply_text(
        f"🍞 {text} Shirmoy non tanlandi.\n\n"
        "🔢 Nechta dona kerak?\n"
        "Masalan: 20",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return MIQDOR


# =========================================================
# MIQDORNI KIRITISH
# =========================================================

async def miqdor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "⬅️ Orqaga":
        if context.user_data.get("non_turi") == "Uy noni":
            return await start(update, context)
        else:
            keyboard = [["Katta", "Kichik"], ["⬅️ Orqaga"]]
            await update.message.reply_text(
                "🍞 Shirmoy non o'lchamini tanlang:",
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
            )
            return OLCHAM

    try:
        quantity = int(text)
        if quantity <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("❌ Faqat musbat son yozing.\nMasalan: 10")
        return MIQDOR

    context.user_data["miqdor"] = quantity

    keyboard = [
        ["🚚 Ha, yetkazib berilsin"],
        ["🏠 O'zim olib ketaman"],
        ["⬅️ Orqaga"],
    ]

    delivery_text = (
        "🚚 Yetkazib berish kerakmi?\n\n"
        "🎁 100 ta yoki undan ko'p bo'lsa — yetkazib berish BEPUL!"
        if quantity >= FREE_DELIVERY_MIN
        else "🚚 Yetkazib berish kerakmi?"
    )

    await update.message.reply_text(
        delivery_text,
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return YETKAZIB


# =========================================================
# YETKAZIB BERISH USULI
# =========================================================

async def yetkazib(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "⬅️ Orqaga":
        keyboard = [["⬅️ Orqaga"]]
        await update.message.reply_text(
            "🔢 Nechta dona kerak?\nMasalan: 20",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return MIQDOR

    quantity = context.user_data.get("miqdor", 0)

    if text == "🚚 Ha, yetkazib berilsin":
        context.user_data["yetkazib"] = "Ha"
        context.user_data["olib_ketish"] = False
        context.user_data["delivery_price"] = (
            0 if quantity >= FREE_DELIVERY_MIN else DELIVERY_PRICE
        )
    elif text == "🏠 O'zim olib ketaman":
        context.user_data["yetkazib"] = "O'zim olib ketaman"
        context.user_data["olib_ketish"] = True
        context.user_data["delivery_price"] = 0
        context.user_data.pop("latitude", None)
        context.user_data.pop("longitude", None)

        await update.message.reply_text(
            f"🍞 Non tayyorlanayotgan joy lokatsiyasi:\n{BAKERY_ADDRESS}"
        )
        await update.message.reply_location(
            latitude=BAKERY_LAT,
            longitude=BAKERY_LON,
        )
    else:
        await update.message.reply_text("❌ Tugmalardan birini tanlang.")
        return YETKAZIB

    keyboard = [["⬅️ Orqaga"]]
    await update.message.reply_text(
        "👤 Ismingizni yozing:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return ISM


# =========================================================
# ISM
# =========================================================

async def ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "⬅️ Orqaga":
        keyboard = [
            ["🚚 Ha, yetkazib berilsin"],
            ["🏠 O'zim olib ketaman"],
            ["⬅️ Orqaga"],
        ]
        await update.message.reply_text(
            "🚚 Yetkazib berish kerakmi?",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return YETKAZIB

    context.user_data["ism"] = text.strip()

    keyboard = [
        [KeyboardButton("📞 Raqamni yuborish", request_contact=True)],
        ["⬅️ Orqaga"],
    ]

    await update.message.reply_text(
        "📞 Telefon raqamingizni kiriting yoki pastdagi tugmani bosing:\n\n"
        "Masalan: +998901234567",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return TELEFON


# =========================================================
# TELEFON RAQAM
# =========================================================

async def telefon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "⬅️ Orqaga":
        keyboard = [["⬅️ Orqaga"]]
        await update.message.reply_text(
            "👤 Ismingizni yozing:",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return ISM

    if update.message.contact:
        phone_number = update.message.contact.phone_number
    elif update.message.text:
        text = update.message.text.strip()
        clean_phone = re.sub(r"[^\d+]", "", text)

        if len(re.sub(r"\D", "", clean_phone)) >= 9:
            phone_number = clean_phone
        else:
            await update.message.reply_text(
                "❌ Noto'g'ri telefon raqami.\nQaytadan kiriting (Masalan: +998901234567):"
            )
            return TELEFON
    else:
        await update.message.reply_text("❌ Telefon raqamingizni yuboring.")
        return TELEFON

    context.user_data["telefon"] = phone_number

    # Agar mijoz o'zi olib ketadigan bo'lsa, lokatsiya so'ramasdan to'g'ri tasdiqlashga o'tadi
    if context.user_data.get("olib_ketish"):
        return await send_order_summary(update, context)

    keyboard = [
        [KeyboardButton("📍 Lokatsiyani yuborish", request_location=True)],
        ["⬅️ Orqaga"],
    ]

    await update.message.reply_text(
        "📍 Endi lokatsiyangizni yuboring:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return LOKATSIYA


# =========================================================
# BUYURTMA XULOSASINI KO'RSATISH
# =========================================================

async def send_order_summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    non_nomi = context.user_data["non_turi"]
    olcham_nomi = context.user_data["olcham"]
    narx = context.user_data["narx"]
    quantity = context.user_data["miqdor"]
    delivery_price = context.user_data["delivery_price"]
    delivery_name = context.user_data["yetkazib"]
    ism_nomi = context.user_data["ism"]
    telefon_nomi = context.user_data["telefon"]

    non_jami = narx * quantity
    jami = non_jami + delivery_price

    summary = (
        "📋 BUYURTMA MA'LUMOTLARI:\n\n"
        f"🥖 Non: {non_nomi} ({olcham_nomi})\n"
        f"🔢 Miqdor: {quantity} dona\n"
        f"👤 Ism: {ism_nomi}\n"
        f"📞 Telefon: {telefon_nomi}\n"
        f"🚚 Usul: {delivery_name}\n\n"
        f"💰 Nonlar: {format_sum(non_jami)} so'm\n"
        f"🚚 Yetkazib berish: {format_sum(delivery_price)} so'm\n"
        f"💵 JAMI: {format_sum(jami)} so'm\n\n"
        "Ma'lumotlar to'g'rimi?"
    )

    keyboard = [
        ["✅ Tasdiqlayman"],
        ["⬅️ Orqaga"],
    ]

    await update.message.reply_text(
        summary,
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )
    return TASDIQLASH


# =========================================================
# LOKATSIYA VA TASDIQLASH KO'RINISHI
# =========================================================

async def lokatsiya(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "⬅️ Orqaga":
        keyboard = [
            [KeyboardButton("📞 Raqamni yuborish", request_contact=True)],
            ["⬅️ Orqaga"],
        ]
        await update.message.reply_text(
            "📞 Telefon raqamingizni kiriting:",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return TELEFON

    if not update.message.location:
        await update.message.reply_text(
            "❌ Iltimos, «📍 Lokatsiyani yuborish» tugmasini bosing."
        )
        return LOKATSIYA

    context.user_data["latitude"] = update.message.location.latitude
    context.user_data["longitude"] = update.message.location.longitude

    return await send_order_summary(update, context)


# =========================================================
# ZAKAZNI ADMIN'GA YUBORISH
# =========================================================

async def tasdiqlash(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "⬅️ Orqaga":
        if context.user_data.get("olib_ketish"):
            keyboard = [
                [KeyboardButton("📞 Raqamni yuborish", request_contact=True)],
                ["⬅️ Orqaga"],
            ]
            await update.message.reply_text(
                "📞 Telefon raqamingizni kiriting:",
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
            )
            return TELEFON

        keyboard = [
            [KeyboardButton("📍 Lokatsiyani yuborish", request_location=True)],
            ["⬅️ Orqaga"],
        ]
        await update.message.reply_text(
            "📍 Lokatsiyangizni yuboring:",
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        )
        return LOKATSIYA

    if text == "✅ Tasdiqlayman":
        non_nomi = context.user_data["non_turi"]
        olcham_nomi = context.user_data["olcham"]
        narx = context.user_data["narx"]
        quantity = context.user_data["miqdor"]
        delivery_price = context.user_data["delivery_price"]
        delivery_name = context.user_data["yetkazib"]
        ism_nomi = context.user_data["ism"]
        telefon_nomi = context.user_data["telefon"]
        lat = context.user_data.get("latitude")
        lon = context.user_data.get("longitude")
        user = update.effective_user

        non_jami = narx * quantity
        jami = non_jami + delivery_price

        admin_text = (
            "🔔 YANGI ZAKAZ!\n\n"
            f"🥖 Non: {non_nomi}\n"
            f"📏 O'lcham: {olcham_nomi}\n"
            f"🔢 Miqdor: {quantity} dona\n\n"
            f"🚚 Usul: {delivery_name}\n"
            f"👤 Ism: {ism_nomi}\n"
            f"📞 Telefon: {telefon_nomi}\n\n"
            f"💰 Non: {format_sum(non_jami)} so'm\n"
            f"🚚 Yetkazib berish: {format_sum(delivery_price)} so'm\n"
            f"💵 JAMI: {format_sum(jami)} so'm"
        )

        contact_url = (
            f"https://t.me/{user.username}"
            if user.username
            else f"tg://user?id={user.id}"
        )
        admin_keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("💬 Mijoz bilan bog'lanish", url=contact_url)]
        ])

        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=admin_text,
                reply_markup=admin_keyboard,
            )
            if lat is not None and lon is not None:
                await context.bot.send_location(
                    chat_id=ADMIN_ID,
                    latitude=lat,
                    longitude=lon,
                )
        except Exception as e:
            logging.error("ADMIN XATOSI: %s", e)

        await update.message.reply_text(
            "✅ BUYURTMA QABUL QILINDI!\n\n"
            "Tez orada siz bilan bog'lanamiz. Rahmat! 😊",
            reply_markup=ReplyKeyboardRemove(),
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    await update.message.reply_text("❌ Iltimos, tugmalardan birini tanlang.")
    return TASDIQLASH


# =========================================================
# CANCEL (/cancel BUYRUG'I UCHUN)
# =========================================================

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Buyurtma bekor qilindi.\nQayta boshlash uchun /start bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


# =========================================================
# MAIN (BOTNI ISHGA TUSHIRISH)
# =========================================================

def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conversation_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NON_TURI: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, non_turi)
            ],
            OLCHAM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, olcham)
            ],
            MIQDOR: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, miqdor)
            ],
            YETKAZIB: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, yetkazib)
            ],
            ISM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ism)
            ],
            TELEFON: [
                MessageHandler(
                    filters.CONTACT | (filters.TEXT & ~filters.COMMAND), telefon
                )
            ],
            LOKATSIYA: [
                MessageHandler(
                    filters.LOCATION | (filters.TEXT & ~filters.COMMAND), lokatsiya
                )
            ],
            TASDIQLASH: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, tasdiqlash)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start)],
    )

    app.add_handler(CommandHandler("id", get_id))
    app.add_handler(conversation_handler)

    print("✅ Non zakaz bot ishlayapti!")
    app.run_polling()


if __name__ == "__main__":
    main()