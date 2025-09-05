# balance_request.py
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from database.database import get_database_connection, get_user_balance
from config import BOT_CONFIG
import logging
from datetime import datetime

# Loglama ayarları
logger = logging.getLogger(__name__)

# Ödeme bilgileri - normalde config'den alınacak
PAYMENT_INFO = {
    'bank': 'X Bankası',
    'account_holder': f"{BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']} Bot Sahibi",
    'iban': 'TR00 0000 0000 0000 0000 0000 00'
}

async def request_balance(update: Update, context):
    """Kullanıcının bakiye talebi oluşturmasını sağlar"""
    query = update.callback_query
    if query:
        await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("50 TL", callback_data="request_balance_50")],
        [InlineKeyboardButton("100 TL", callback_data="request_balance_100")],
        [InlineKeyboardButton("200 TL", callback_data="request_balance_200")],
        [InlineKeyboardButton("500 TL", callback_data="request_balance_500")],
        [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
    ]
    
    character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
    message_text = (
        f"💰 *{character_name} Bakiye Yükleme Talebi*\n\n"
        "Yüklemek istediğiniz bakiye tutarını seçin.\n"
        "Talep oluşturduktan sonra ödeme bilgileri size iletilecektir.\n"
        "Ödemenizi tamamladıktan sonra, yöneticilerimiz bakiyenizi manuel olarak yükleyecektir."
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

async def handle_balance_request(update: Update, context):
    """Bakiye talebini işler ve kaydeder"""
    query = update.callback_query
    await query.answer()
    
    amount = query.data.replace("request_balance_", "")
    user_id = update.effective_user.id
    username = update.effective_user.username or "Kullanıcı adı yok"
    first_name = update.effective_user.first_name or ""
    last_name = update.effective_user.last_name or ""
    full_name = f"{first_name} {last_name}".strip()
    
    # Talebi veritabanına kaydet
    conn = get_database_connection()
    if not conn:
        await query.message.reply_text("❌ Talebiniz kaydedilirken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
        return

    try:
        with conn.cursor() as cur:
            # Önce balance_requests tablosunu oluştur (eğer yoksa)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS balance_requests (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    username TEXT,
                    full_name TEXT,
                    amount NUMERIC(10,2) NOT NULL,
                    status TEXT DEFAULT 'pending',
                    request_time TIMESTAMP DEFAULT NOW(),
                    processed_time TIMESTAMP,
                    admin_note TEXT
                );
            """)
            
            # Talebi ekle
            cur.execute("""
                INSERT INTO balance_requests 
                (user_id, username, full_name, amount) 
                VALUES (%s, %s, %s, %s)
                RETURNING id;
            """, (user_id, username, full_name, amount))
            
            request_id = cur.fetchone()[0]
            conn.commit()
            
            character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
            
            # Kullanıcıya bilgi ver
            payment_info = (
                f"🔹 *{character_name} Bakiye Yükleme Talebi Oluşturuldu* 🔹\n\n"
                f"Talep No: `{request_id}`\n"
                f"Tutar: *{amount} TL*\n"
                f"Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
                f"Lütfen aşağıdaki hesaba ödemenizi yapın:\n\n"
                f"*Banka:* {PAYMENT_INFO['bank']}\n"
                f"*Hesap Sahibi:* {PAYMENT_INFO['account_holder']}\n"
                f"*IBAN:* {PAYMENT_INFO['iban']}\n\n"
                f"Ödeme açıklamasına *mutlaka talep numaranızı* yazın!\n"
                f"Örnek açıklama: `{character_name} Bakiye {request_id}`\n\n"
                f"Ödeme yapıldıktan sonra bakiyeniz 24 saat içinde hesabınıza tanımlanacaktır."
            )
            
            # Uyarı grubuna bildirim gönder
            admin_notification = (
                f"💰 *Yeni Bakiye Talebi*\n"
                f"Talep No: `{request_id}`\n"
                f"Kullanıcı ID: `{user_id}`\n"
                f"Kullanıcı Adı: @{username}\n"
                f"İsim: {full_name}\n"
                f"Tutar: *{amount} TL*\n"
                f"Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
            )
            
            # Uyarı grubuna bildirim gönder
            if BOT_CONFIG['WARN_GROUP_ID'] > 0:
                try:
                    await context.bot.send_message(
                        chat_id=BOT_CONFIG['WARN_GROUP_ID'],
                        text=admin_notification,
                        parse_mode='Markdown'
                    )
                    logger.info(f"Uyarı grubuna bildirim gönderildi: {BOT_CONFIG['WARN_GROUP_ID']}")
                except Exception as e:
                    logger.error(f"Uyarı grubuna bildirim gönderilirken hata: {e}")
            
            # Botun sahibine direkt mesaj gönder
            try:
                await context.bot.send_message(
                    chat_id=BOT_CONFIG['BOT_OWNER_ID'],
                    text=admin_notification,
                    parse_mode='Markdown'
                )
                logger.info(f"Bot sahibine bildirim gönderildi: {BOT_CONFIG['BOT_OWNER_ID']}")
            except Exception as e:
                logger.error(f"Bot sahibine bildirim gönderilirken hata: {e}")
            
            # Kullanıcıya ödeme bilgilerini gönder
            await query.message.edit_text(
                payment_info,
                parse_mode='Markdown'
            )
            
    except Exception as e:
        logger.error(f"Bakiye talebi işlenirken hata: {e}")
        conn.rollback()
        await query.message.reply_text("❌ Talebiniz işlenirken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
    finally:
        conn.close()

async def list_balance_requests(update: Update, context):
    """Admin için bekleyen bakiye taleplerini listeler"""
    from admin import is_admin
    
    query = update.callback_query
    if query:
        await query.answer()
    
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        message = "❌ Bu işlem için yetkiniz bulunmuyor."
        if query:
            await query.message.reply_text(message)
        else:
            await update.message.reply_text(message)
        return
    
    conn = get_database_connection()
    if not conn:
        await query.message.reply_text("❌ Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        with conn.cursor() as cur:
            # Bekleyen talepleri getir
            cur.execute("""
                SELECT id, user_id, username, full_name, amount, request_time
                FROM balance_requests
                WHERE status = 'pending'
                ORDER BY request_time DESC
                LIMIT 10;
            """)
            
            requests = cur.fetchall()
            character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
            
            if not requests:
                message_text = f"📝 Bekleyen {character_name} bakiye talebi bulunmuyor."
                keyboard = [[InlineKeyboardButton("« Admin Paneli", callback_data="admin_panel")]]
                
                await query.message.edit_text(
                    message_text,
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                return
            
            message_text = f"📋 *{character_name} Bekleyen Bakiye Talepleri*\n\n"
            keyboard = []
            
            for req in requests:
                req_id, req_user_id, req_username, req_fullname, req_amount, req_time = req
                message_text += (
                    f"*ID:* `{req_id}`\n"
                    f"*Kullanıcı:* `{req_user_id}` (@{req_username})\n"
                    f"*İsim:* {req_fullname}\n"
                    f"*Tutar:* {req_amount} TL\n"
                    f"*Tarih:* {req_time.strftime('%d.%m.%Y %H:%M')}\n\n"
                )
                
                keyboard.append([
                    InlineKeyboardButton(
                        f"✅ Onayla #{req_id}", 
                        callback_data=f"approve_balance_{req_id}_{req_user_id}_{req_amount}"
                    )
                ])
            
            keyboard.append([InlineKeyboardButton("« Admin Paneli", callback_data="admin_panel")])
            
            await query.message.edit_text(
                message_text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
    except Exception as e:
        logger.error(f"Bakiye talepleri listelenirken hata: {e}")
        await query.message.reply_text("❌ Talepler listelenirken bir hata oluştu.")
    finally:
        conn.close()

async def approve_balance_request(update: Update, context):
    """Admin tarafından bakiye talebini onaylar"""
    from admin import is_admin
    from database import update_user_balance
    
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await query.message.reply_text("❌ Bu işlem için yetkiniz bulunmuyor.")
        return
    
    # callback_data formatı: approve_balance_request_id_user_id_amount
    data_parts = query.data.split('_')
    if len(data_parts) < 5:
        await query.message.reply_text("❌ Geçersiz istek.")
        return
    
    request_id = int(data_parts[2])
    target_user_id = int(data_parts[3])
    amount = float(data_parts[4])
    
    conn = get_database_connection()
    if not conn:
        await query.message.reply_text("❌ Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        # Bakiyeyi güncelle
        if update_user_balance(target_user_id, amount):
            new_balance = get_user_balance(target_user_id)
            
            # Talep durumunu güncelle
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE balance_requests
                    SET status = 'approved', processed_time = NOW(), admin_note = %s
                    WHERE id = %s;
                """, (f"Admin {user_id} tarafından onaylandı", request_id))
                conn.commit()
            
            character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
            
            # Kullanıcıya bildirim gönder
            try:
                await context.bot.send_message(
                    chat_id=target_user_id,
                    text=f"💰 *{character_name} Bakiye Yükleme Onaylandı*\n\n"
                         f"Talep No: `{request_id}`\n"
                         f"Yüklenen miktar: *{amount} TL*\n"
                         f"Yeni bakiyeniz: *{new_balance} TL*\n\n"
                         f"İyi kullanımlar dileriz!",
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Kullanıcıya onay bildirimi gönderilirken hata: {e}")
            
            # Uyarı grubuna bildir
            if BOT_CONFIG['WARN_GROUP_ID'] > 0:
                try:
                    await context.bot.send_message(
                        chat_id=BOT_CONFIG['WARN_GROUP_ID'],
                        text=f"✅ *Bakiye Talebi Onaylandı*\n\n"
                             f"Talep No: `{request_id}`\n"
                             f"Onaylayan Admin: `{user_id}`\n"
                             f"Kullanıcı: `{target_user_id}`\n"
                             f"Yüklenen: *{amount} TL*\n"
                             f"Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                        parse_mode='Markdown'
                    )
                except Exception as e:
                    logger.error(f"Uyarı grubuna onay bildirimi gönderilirken hata: {e}")
            
            await query.message.reply_text(
                f"✅ Bakiye talebi onaylandı!\n"
                f"👤 Kullanıcı: {target_user_id}\n"
                f"💰 Yüklenen: {amount} TL\n"
                f"💵 Yeni bakiye: {new_balance} TL"
            )
            
            # Admin paneline yönlendir
            await list_balance_requests(update, context)
            
        else:
            await query.message.reply_text("❌ Bakiye güncellenirken bir hata oluştu.")
    except Exception as e:
        logger.error(f"Bakiye talebi onaylanırken hata: {e}")
        conn.rollback()
        await query.message.reply_text(f"❌ İşlem sırasında hata: {str(e)}")
    finally:
        conn.close()