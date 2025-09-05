import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import BOT_CONFIG
from database.database import get_database_connection

# Loglama ayarları
logger = logging.getLogger(__name__)

# Premium paket fiyatları ve süreleri
PREMIUM_PRICES = {
    "7_day": {"price": 50, "days": 7},
    "30_day": {"price": 150, "days": 30},
    "90_day": {"price": 350, "days": 90}
}

async def premium_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    /premium komutunu işler ve kullanıcıya premium üyelik menüsünü gösterir.
    """
    try:
        user_id = update.effective_user.id
        logger.debug(f"Premium menu çağrıldı: user_id={user_id}")
        
        # Kullanıcının premium durumunu al
        status = get_premium_status(user_id)
        
        # Bot karakter adı
        character_name = BOT_CONFIG.get('BEHAVIOR', {}).get('CHARACTER_NAME', 'Bot')
        
        # Mesaj metnini oluştur
        message_text = (
            f"🌟 *{character_name} Premium Üyelik*\n\n"
            f"📌 Durum: {'Premium' if status['is_premium'] else 'Standart'}\n"
        )
        
        if status['is_premium']:
            message_text += (
                f"⏳ Kalan Süre: {status['days_left']} gün\n"
                f"📅 Bitiş: {status['expires_at']}\n"
            )
        
        message_text += (
            "\n💎 Premium Avantajları:\n"
            "• Günlük 4 fotoğraf analizi\n"
            "• Öncelikli destek\n"
            "\n📦 Paketler:\n"
        )
        
        # Butonlar
        keyboard = [
            [InlineKeyboardButton("7 Gün - 50 TL", callback_data="buy_premium_7_day")],
            [InlineKeyboardButton("30 Gün - 150 TL", callback_data="buy_premium_30_day")],
            [InlineKeyboardButton("90 Gün - 350 TL", callback_data="buy_premium_90_day")],
            [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
        ]
        
        # Mesajı gönder veya güncelle
        if update.callback_query:
            await update.callback_query.message.edit_text(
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
            
    except Exception as e:
        logger.error(f"Premium menu sırasında hata: {e}")
        error_message = "Bir hata oluştu, lütfen daha sonra tekrar deneyin."
        if update.callback_query:
            await update.callback_query.message.edit_text(error_message)
        else:
            await update.message.reply_text(error_message)

def get_premium_status(user_id: int) -> dict:
    """
    Kullanıcının premium durumunu kontrol eder.
    """
    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        return {"is_premium": False, "days_left": 0, "expires_at": None}
    
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT premium_until FROM premium_users WHERE user_id = %s",
                (user_id,)
            )
            result = cur.fetchone()
            
            if not result or result[0] < datetime.now():
                return {"is_premium": False, "days_left": 0, "expires_at": None}
            
            expires_at = result[0]
            days_left = (expires_at - datetime.now()).days + 1
            
            return {
                "is_premium": True,
                "days_left": days_left,
                "expires_at": expires_at.strftime("%d.%m.%Y")
            }
    except Exception as e:
        logger.error(f"Premium durum kontrolü sırasında hata: {e}")
        return {"is_premium": False, "days_left": 0, "expires_at": None}
    finally:
        if conn:
            conn.close()

async def buy_premium(update: Update, context: ContextTypes.DEFAULT_TYPE, package: str):
    """
    Premium satın alma işlemini gerçekleştirir.
    """
    user_id = update.effective_user.id
    logger.debug(f"Premium satın alma işlemi: user_id={user_id}, package={package}")
    
    if package not in PREMIUM_PRICES:
        return False, "Geçersiz paket seçimi."
    
    price = PREMIUM_PRICES[package]["price"]
    days = PREMIUM_PRICES[package]["days"]
    
    # Kullanıcı bakiyesini kontrol et
    from database import get_user_balance
    balance = get_user_balance(user_id)
    
    if balance < price:
        return False, f"Yetersiz bakiye! Mevcut: {balance} TL, Gerekli: {price} TL"
    
    # Veritabanı bağlantısı
    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        return False, "Satın alma işlemi başarısız, lütfen tekrar deneyin."
    
    try:
        with conn.cursor() as cur:
            # Mevcut premium durumunu kontrol et
            cur.execute(
                "SELECT premium_until FROM premium_users WHERE user_id = %s",
                (user_id,)
            )
            current_expiry = cur.fetchone()
            
            # Yeni bitiş tarihini hesapla
            now = datetime.now()
            if current_expiry and current_expiry[0] > now:
                new_expiry = current_expiry[0] + timedelta(days=days)
            else:
                new_expiry = now + timedelta(days=days)
            
            # Premium durumunu güncelle
            cur.execute(
                """
                INSERT INTO premium_users (user_id, premium_until)
                VALUES (%s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET premium_until = EXCLUDED.premium_until
                """,
                (user_id, new_expiry)
            )
            
            # Bakiyeyi güncelle
            cur.execute(
                "UPDATE users_balance SET balance = balance - %s WHERE user_id = %s",
                (price, user_id)
            )
            
            conn.commit()
            logger.info(f"Premium satın alındı: user_id={user_id}, package={package}")
            return True, f"✅ {days} günlük premium üyelik başarıyla satın alındı!"
            
    except Exception as e:
        conn.rollback()
        logger.error(f"Premium satın alma sırasında hata: {e}")
        return False, "Satın alma işlemi başarısız, lütfen tekrar deneyin."
    finally:
        if conn:
            conn.close()