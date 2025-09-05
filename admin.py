# admin.py
from database.database import update_user_balance, get_user_balance
import logging
from config import BOT_CONFIG

# Config'den owner ID değerini al
BOT_OWNER_ID = BOT_CONFIG['BOT_OWNER_ID']

def is_admin(user_id: int) -> bool:
    """Kullanıcının admin olup olmadığını kontrol eder"""
    return user_id == BOT_OWNER_ID

async def admin_add_balance(update, context):
    """Admin tarafından kullanıcıya bakiye ekler"""
    user_id = update.effective_user.id
    
    # Admin kontrolü
    if not is_admin(user_id):
        await update.message.reply_text("❌ Bu komutu kullanma yetkiniz yok!")
        return
    
    # Komut formatını kontrol et
    try:
        # /add_balance user_id amount
        args = context.args
        if len(args) != 2:
            await update.message.reply_text(
                "❌ Yanlış komut formatı.\n"
                "Doğru format: /add_balance <user_id> <miktar>"
            )
            return
        
        target_user_id = int(args[0])
        amount = float(args[1])
        
        # Bakiyeyi güncelle
        if update_user_balance(target_user_id, amount):
            new_balance = get_user_balance(target_user_id)
            await update.message.reply_text(
                f"✅ Bakiye başarıyla güncellendi!\n"
                f"👤 Kullanıcı: {target_user_id}\n"
                f"💰 Eklenen: {amount} TL\n"
                f"💵 Yeni bakiye: {new_balance} TL"
            )
            
            # Uyarı grubuna bildirim gönder
            try:
                if BOT_CONFIG['WARN_GROUP_ID'] > 0:
                    await context.bot.send_message(
                        chat_id=BOT_CONFIG['WARN_GROUP_ID'],
                        text=f"💰 *Bakiye Güncelleme Bildirimi*\n\n"
                             f"Admin: {user_id}\n"
                             f"Kullanıcı: {target_user_id}\n"
                             f"Miktar: {amount} TL\n"
                             f"Yeni Bakiye: {new_balance} TL",
                        parse_mode='Markdown'
                    )
            except Exception as e:
                logger.error(f"Uyarı grubuna bildirim gönderilirken hata: {e}")
                
            # Kullanıcıya bildirim gönder
            try:
                await context.bot.send_message(
                    chat_id=target_user_id,
                    text=f"💰 *Bakiye Güncelleme Bildirimi*\n\n"
                         f"Hesabınıza *{amount} TL* bakiye eklendi.\n"
                         f"Yeni bakiyeniz: *{new_balance} TL*",
                    parse_mode='Markdown'
                )
                logger.info(f"Kullanıcı {target_user_id}'e bakiye bildirimi gönderildi")
            except Exception as e:
                logger.error(f"Kullanıcıya bildirim gönderilirken hata: {e}")
        else:
            await update.message.reply_text("❌ Bakiye güncellenirken bir hata oluştu.")
    except ValueError:
        await update.message.reply_text("❌ Geçersiz kullanıcı ID veya miktar!")
    except Exception as e:
        logger.error(f"Admin bakiye ekleme sırasında hata: {e}")
        await update.message.reply_text(f"❌ Beklenmeyen hata: {str(e)}")

async def admin_panel(update, context):
    """Admin kontrol panelini gösterir"""
    from telegram import InlineKeyboardMarkup, InlineKeyboardButton
    
    query = update.callback_query
    if query:
        await query.answer()
    
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        message = "❌ Admin yetkileriniz bulunmuyor."
        if query:
            await query.message.reply_text(message)
        else:
            await update.message.reply_text(message)
        return
    
    keyboard = [
        [InlineKeyboardButton("📊 Bakiye Talepleri", callback_data="admin_balance_requests")],
        [InlineKeyboardButton("👥 Kullanıcı Yönetimi", callback_data="admin_user_management")],
        [InlineKeyboardButton("📈 İstatistikler", callback_data="admin_stats")],
        [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
    ]
    
    message_text = (
        f"🔐 *{BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']} Admin Kontrol Paneli*\n\n"
        "Lütfen yapmak istediğiniz işlemi seçin:"
    )
    
    if query:
        await query.message.edit_text(
            message_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            message_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )