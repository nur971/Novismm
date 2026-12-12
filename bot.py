
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

from config import BOT_TOKEN, OWNER_ID, OWNER_USERNAME
from database import (
    init_db, add_channel, get_channels, get_channel,
    set_auto, set_service, remove_channel,
    save_post, add_order, recent_orders
)
from keyboards import (
    main_keyboard, channel_keyboard, channel_settings
)


def owner(user_id):
    return user_id == OWNER_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not owner(update.effective_user.id):
        await update.message.reply_text(
            "দুঃখিত! এই বটটি আপনার ব্যবহারযোগ্য নয়।\n\n"
            "আপনার ভিউ এবং রিঅ্যাকশন প্রয়োজন হলে ইনবক্স করুন।\n\n"
            f"Owner: @{OWNER_USERNAME}"
        )
        return

    await update.message.reply_text(
        "👑 VORTEX SMM BOT\n\nOwner Dashboard",
        reply_markup=main_keyboard()
    )


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query

    if not owner(q.from_user.id):
        await q.answer("Access Denied", show_alert=True)
        return

    await q.answer()
    data = q.data

    if data == "home":
        context.user_data.pop("adding_channel", None)
        await q.edit_message_text(
            "👑 VORTEX SMM BOT",
            reply_markup=main_keyboard()
        )

    elif data == "channels":
        context.user_data.pop("adding_channel", None)
        channels = get_channels()
        await q.edit_message_text(
            f"📺 Channel Management\nTotal: {len(channels)}",
            reply_markup=channel_keyboard(channels)
        )

    elif data == "add":
        context.user_data["adding_channel"] = True
        await q.edit_message_text(
            "চ্যানেলের @username পাঠাও।\n"
            "প্রথমে বটকে Channel Admin করো।"
        )

    elif data.startswith("channel:"):
        cid = int(data.split(":")[1])
        ch = get_channel(cid)

        if ch:
            await q.edit_message_text(
                f"📺 {ch['title']}\n"
                f"Service: {ch['service']}\n"
                f"Quantity: {ch['quantity']}",
                reply_markup=channel_settings(ch)
            )

    elif data.startswith("toggle:"):
        cid = int(data.split(":")[1])
        ch = get_channel(cid)

        if ch:
            set_auto(cid, not ch["auto_mode"])
            ch = get_channel(cid)
            await q.edit_message_text(
                f"📺 {ch['title']}\nAuto Mode updated.",
                reply_markup=channel_settings(ch)
            )

    elif data.startswith("remove:"):
        cid = int(data.split(":")[1])
        remove_channel(cid)
        channels = get_channels()

        await q.edit_message_text(
            "Channel removed.",
            reply_markup=channel_keyboard(channels)
        )

    elif data.startswith("service:"):
        cid = int(data.split(":")[1])
        context.user_data["editing_channel"] = cid

        await q.edit_message_text(
            "Service নির্বাচন করো:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "📢 Promotion",
                    callback_data="setservice:promotion"
                )],
                [InlineKeyboardButton(
                    "📣 Advertisement",
                    callback_data="setservice:advertisement"
                )],
                [InlineKeyboardButton(
                    "⬅️ Back",
                    callback_data=f"channel:{cid}"
                )]
            ])
        )

    elif data.startswith("setservice:"):
        cid = context.user_data.get("editing_channel")
        if cid and get_channel(cid):
            service = data.split(":")[1]
            ch = get_channel(cid)
            set_service(cid, service, ch["quantity"])
            await q.edit_message_text(
                "✅ Service settings updated.",
                reply_markup=channel_settings(get_channel(cid))
            )

    elif data == "history":
        orders = recent_orders()
        if not orders:
            message = "এখনো কোনো অর্ডার নেই।"
        else:
            message = "📦 Recent History\n\n"
            for order in orders:
                message += (
                    f"Order #{order['id']}\n"
                    f"Service: {order['service']}\n"
                    f"Status: {order['status']}\n\n"
                )

        await q.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "⬅️ Main Menu",
                    callback_data="home"
                )]
            ])
        )

    elif data == "stats":
        channels = get_channels()
        enabled = sum(ch["auto_mode"] for ch in channels)

        await q.edit_message_text(
            f"📊 Dashboard\n\n"
            f"Total Channels: {len(channels)}\n"
            f"Auto Enabled: {enabled}",
            reply_markup=main_keyboard()
        )


async def receive_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not owner(update.effective_user.id):
        return

    if not context.user_data.get("adding_channel"):
        return

    username = update.message.text.strip()

    if not username.startswith("@"):
        await update.message.reply_text("সঠিক @username পাঠাও।")
        return

    try:
        chat = await context.bot.get_chat(username)

        if chat.type != "channel":
            raise ValueError("Not a channel")

        member = await context.bot.get_chat_member(
            chat.id, context.bot.id
        )

        if member.status != "administrator":
            await update.message.reply_text(
                "বটকে আগে Channel Admin করতে হবে।"
            )
            return

        add_channel(chat.id, chat.username, chat.title)
        context.user_data.pop("adding_channel", None)

        await update.message.reply_text(
            f"✅ Channel Added!\n{chat.title}",
            reply_markup=main_keyboard()
        )

    except Exception as error:
        print("Channel error:", type(error).__name__)
        await update.message.reply_text(
            "Channel যোগ করা যায়নি। Username ও Admin permission পরীক্ষা করো।"
        )


async def new_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    post = update.channel_post

    if not post:
        return

    channels = get_channels()

    for ch in channels:
        if str(post.chat.id) != ch["chat_id"]:
            continue

        url = (
            f"https://t.me/{post.chat.username}/{post.message_id}"
            if post.chat.username else None
        )

        post_id = save_post(
            ch["id"], post.message_id, url
        )

        if post_id is None:
            return

        if ch["auto_mode"]:
            await context.bot.send_message(
                OWNER_ID,
                "🆕 New Channel Post Detected\n\n"
                f"Channel: {ch['title']}\n"
                f"Service: {ch['service']}\n"
                f"Configured Quantity: {ch['quantity']}\n"
                f"Post: {url or 'Private channel post'}\n\n"
                "Promotion requires an authorized campaign workflow."
            )
        else:
            await context.bot.send_message(
                OWNER_ID,
                f"🆕 New post: {ch['title']}\n"
                f"Auto Mode is OFF.\n"
                f"Post: {url or 'Private channel post'}"
            )

        break


async def error_handler(update, context):
    print("Application error:", type(context.error).__name__)


def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receive_channel)
    )
    app.add_handler(
        MessageHandler(filters.UpdateType.CHANNEL_POST, new_post)
    )

    app.add_error_handler(error_handler)

    print("VORTEX SMM BOT started.")

    app.run_polling(
        allowed_updates=["message", "callback_query", "channel_post"]
    )


if __name__ == "__main__":
    main()
