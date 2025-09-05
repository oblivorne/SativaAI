# photo_limit.py
from datetime import datetime, date
from database.database import get_database_connection, get_daily_photo_limit, is_premium_user, is_admin_in_db
import logging
# photo_limit.py başına ekle:
from config import BOT_CONFIG

logger = logging.getLogger(__name__)

def increment_photo_usage(user_id: int):
    """
    Kullanıcının günlük fotoğraf kullanımını bir artırır
    """
    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        return False
    
    try:
        with conn.cursor() as cur:
            # Güncel tarihi al
            today = date.today()
            
            # Premium kullanıcı kontrolü
            cur.execute("""
                SELECT 1 FROM premium_users 
                WHERE user_id = %s AND premium_until > CURRENT_TIMESTAMP
            """, (user_id,))
            is_premium = cur.fetchone() is not None

            # Günlük limit belirleme
            daily_limit = 4 if is_premium else 1
            
            # Günlük fotoğraf kullanımını güncelle
            cur.execute("""
                INSERT INTO photo_limits (user_id, daily_photos_used, last_usage_date)
                VALUES (%s, 1, %s)
                ON CONFLICT (user_id) DO UPDATE 
                SET 
                    daily_photos_used = CASE 
                        WHEN photo_limits.last_usage_date < %s 
                        THEN 1 
                        WHEN photo_limits.daily_photos_used < %s 
                        THEN photo_limits.daily_photos_used + 1 
                        ELSE photo_limits.daily_photos_used 
                    END,
                    last_usage_date = %s
                RETURNING daily_photos_used
            """, (user_id, today, today, daily_limit, today))
            
            usage_result = cur.fetchone()
            conn.commit()
            
            # Eğer kullanım limiti aşıldıysa False döndür
            return usage_result[0] <= daily_limit
    except Exception as e:
        logger.error(f"Fotoğraf kullanımı artırılırken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

async def check_photo_limit(update, context):
    """
    Kullanıcının fotoğraf analiz hakkını kontrol eder
    """
    from telegram import InlineKeyboardMarkup, InlineKeyboardButton
    
    user_id = update.effective_user.id
    
    # Admin ve bot sahibi için limitsiz
    if user_id == BOT_CONFIG['BOT_OWNER_ID'] or is_admin_in_db(user_id):
        return True
    
    # Premium kullanıcı kontrolü
    premium_status = is_premium_user(user_id)
    # Normal kullanıcılar için 1, premium kullanıcılar için 4 hak
    daily_limit = 4 if premium_status else 1
    
    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        # Veritabanı bağlantısı yoksa, kullanıcıya bir hak tanıyalım
        return True
    
    try:
        with conn.cursor() as cur:
            today = date.today()
            
            # Önce kayıt var mı kontrol et
            cur.execute("""
                SELECT daily_photos_used 
                FROM photo_limits 
                WHERE user_id = %s AND last_usage_date = %s
            """, (user_id, today))
            
            result = cur.fetchone()
            
            # Eğer kayıt yoksa, yeni kayıt oluştur
            if not result:
                # Bugün için yeni kayıt oluştur
                cur.execute("""
                    INSERT INTO photo_limits (user_id, daily_photos_used, last_usage_date)
                    VALUES (%s, 0, %s)
                """, (user_id, today))
                conn.commit()
                current_usage = 0
            else:
                current_usage = result[0]
            
            # Limite ulaşıldı mı kontrol et
            if current_usage >= daily_limit:
                message = (
                    f"⚠️ Bugünkü {daily_limit} fotoğraf analiz hakkınız dolmuştur.\n\n"
                    f"{'Premium üyeliğiniz aktif olduğu halde günlük limitinize ulaştınız.' if premium_status else 'Premium üye olarak günlük 4 fotoğraf analiz hakkına sahip olabilirsiniz.'}\n\n"
                    "Yarın tekrar deneyebilir veya premium üyelik satın alabilirsiniz."
                )
                await update.message.reply_text(message, reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🌟 Premium Satın Al", callback_data="premium_menu")]
                ]))
                return False
            
            return True
    except Exception as e:
        logger.error(f"Fotoğraf limit kontrolünde hata: {e}")
        # Hata durumunda kullanıcıya bir şans verin
        return True
    finally:
        conn.close()