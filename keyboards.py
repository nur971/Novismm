
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📺 Channels", callback_data="channels")],
        [InlineKeyboardButton("📦 Order History", callback_data="history")],
        [InlineKeyboardButton("📊 Dashboard", callback_data="stats")]
    ])


def channel_keyboard(channels):
    rows = []

    for ch in channels:
        rows.append([
            InlineKeyboardButton(
                f"📺 {ch['title']}",
                callback_data=f"channel:{ch['id']}"
            )
        ])

    rows.append([
        InlineKeyboardButton(
            "➕ Add Channel",
            callback_data="add"
        )
    ])

    rows.append([
        InlineKeyboardButton(
            "⬅️ Main Menu",
            callback_data="home"
        )
    ])

    return InlineKeyboardMarkup(rows)


def channel_settings(ch):
    auto = "ON 🟢" if ch["auto_mode"] else "OFF 🔴"

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"Auto Mode: {auto}",
            callback_data=f"toggle:{ch['id']}"
        )],
        [InlineKeyboardButton(
            "⚙️ Service Settings",
            callback_data=f"service:{ch['id']}"
        )],
        [InlineKeyboardButton(
            "❌ Remove Channel",
            callback_data=f"remove:{ch['id']}"
        )],
        [InlineKeyboardButton(
            "⬅️ Channels",
            callback_data="channels"
        )]
    ])
