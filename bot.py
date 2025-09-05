# Standard Library Imports
import os
import sys
import re
import json
import logging
import aiohttp
from langdetect import DetectorFactory, detect
from datetime import datetime, timezone, timedelta, date
from collections import defaultdict
from functools import lru_cache
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import http.client
import random
import time
from asyncio import get_event_loop
from concurrent.futures import ThreadPoolExecutor

# Third-party Library Imports
from photo_limit import check_photo_limit
import asyncpg
import psycopg2
from psycopg2 import Error
from dotenv import load_dotenv
import openai
from openai import AsyncOpenAI  # Asenkron istemci için import ekle
import cloudscraper
from fake_useragent import UserAgent
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    CallbackQueryHandler,
    CallbackContext,
    filters
)
from telegram.error import BadRequest
from menu_handlers import start
from admin import admin_add_balance, admin_panel
from premium import get_premium_status

# Local Module Imports
from database.database import (
    get_user_balance,
    get_daily_photo_limit,
    get_database_connection,
    init_database,
    init_admin_system,
    add_admin_to_db,
    remove_admin_from_db,
    get_all_admins,
    is_admin_in_db,
    set_premium_user,
    # Yeni eklenecek importlar
    init_balance_system,
    save_balance_request,
    get_pending_requests,
    get_request_details,
    update_request_status
)
from database.models import StrainDatabase
from utils.strain_utils import extract_strain_name
from utils.data_fetcher import fetch_strain_data
from config import BOT_CONFIG, get_prompt, DEFAULT_PERMISSIONS, RESTRICTED_PERMISSIONS

async def startup():
    # Burada başlangıç işlemlerini gerçekleştirin
    # Örneğin, veritabanı bağlantısı, API kontrolü vb.
    logger.info("Başlangıç işlemleri yapılıyor...")
    # Örnek: await database.connect()
    # Örnek: await api.initialize()
    

DATABASE_URL = BOT_CONFIG['DATABASE_URL']
strain_db = StrainDatabase(db_url=DATABASE_URL)

FLAVOR_TRANSLATIONS = BOT_CONFIG['TRANSLATIONS']['FLAVOR_TRANSLATIONS']
EFFECT_TRANSLATIONS = BOT_CONFIG['TRANSLATIONS']['EFFECT_TRANSLATIONS']
HELPS_WITH_TRANSLATIONS = BOT_CONFIG['TRANSLATIONS']['HELPS_WITH_TRANSLATIONS']
NEGATIVE_TRANSLATIONS = BOT_CONFIG['TRANSLATIONS']['NEGATIVE_TRANSLATIONS']
# Örnek kullanım: BOT_CONFIG içindeki anahtarlara erişim
character_name = BOT_CONFIG['BEHAVIOR'].get('CHARACTER_NAME'.lower())
partner_name = BOT_CONFIG['BEHAVIOR'].get('PARTNER_NAME'.lower())
legal_jurisdiction = BOT_CONFIG['BEHAVIOR'].get('LEGAL_JURISDICTION'.lower())

# Örnek kullanım: PROMPTS içindeki anahtarlara erişim
base_character_prompt = BOT_CONFIG['PROMPTS'].get('BASE_CHARACTER'.lower())

from global_manager import global_manager

DetectorFactory.seed = 0

# Global sabitler
CANNABIS_KEYWORDS = frozenset([
    # Temel terimler
    "cannabis", "esrar", "marijuana", "weed", "thc", "cbd", "strain", "kenevir",
    
    # Sokak terimleri ve argolar
    "kubar", "kova", "skunk", "joint", "bong", "dab", "kush", "hash", "haşhaş",
    "ot", "grass", "dope", "pot", "ganja", "mary jane", "kush", "dank", "mal",
    "yeşil", "çimen", "sigara", "tütün", "sarma", "duman", "buhar", "kafa", 
    "kafası", "keyif", "keyiflik", "malzeme", "madde", "paket", "gram", "yarım",
    
    # Tüketim metodları ve araçları
    "sarma", "içmek", "tüttürmek", "yakmak", "buharlaştırma", "vape", "vapo",
    "dabbing", "edible", "yenilebilir", "yağ", "tinktur", "damla", "krem",
    "merhem", "balm", "salve", "sprey", "oil", "concentrate", "reçine",
    
    # Yetiştirme terimleri
    "grow", "yetiştirme", "tohum", "fide", "klon", "hydro", "toprak", "soil",
    "indoor", "outdoor", "greenhouse", "sera", "led", "hps", "nutrients", "besin",
    "gübre", "ph", "ec", "ppm", "sulama", "havalandırma", "fan", "filtre",
    "karbon", "carbon", "co2", "ışık", "light", "watt", "lumen", "par",
    
    # Etkiler ve durumlar
    "high", "stoned", "kafası", "trip", "buzz", "munchies", "couch lock",
    "relax", "rahat", "sakin", "huzur", "enerji", "focus", "odak", "uyku",
    "uykusuzluk", "yorgunluk", "ağrı", "acı", "rahatlama", "gevşeme",
    
    # Tıbbi terimler
    "medikal", "terapötik", "analjezik", "antienflamatuar", "anksiyete",
    "depresyon", "ağrı", "kramp", "migren", "uykusuzluk", "bulantı", "kusma",
    "iştah", "spazm", "epilepsi", "sara", "kanser", "glikom", "ms", "aids",
    
    # Ürün çeşitleri ve genetik
    "indica", "sativa", "hybrid", "ruderalis", "feminized", "autoflower",
    "regular", "sensi", "purple", "haze", "diesel", "widow", "cookies",
    "kush", "og", "gelato", "runtz", "zkittlez", "cake", "punch", "breath",
    
    # Hazırlama/İşleme terimleri
    "kürlenme", "kurutma", "trimming", "budama", "manikür", "ekstraksiyon",
    "konsantre", "shatter", "wax", "rosin", "budder", "live resin", "distilat",
    "isolate", "crystal", "kristal", "hash", "bubble", "kief", "polen",
    
    # Ekipman ve aksesuarlar
    "grinder", "öğütücü", "papers", "kağıt", "filtre", "çakmak", "lighter",
    "torch", "scale", "terazi", "mason jar", "kavanoz", "vakum", "poşet",
    "paket", "çanta", "kutu", "box", "stash", "saklama", "depolama",
    
    # Kültürel terimler
    "420", "710", "4/20", "7/10", "wake and bake", "hotbox", "session",
    "sesh", "puff puff pass", "bowl", "bud", "nug", "cola", "head stash",
    
    # Yeni nesil ürünler
    "cart", "kartuş", "pod", "pen", "dab rig", "e-nail", "enail", "press",
    "rosin press", "bubble bag", "mesh", "screen", "kief box", "trim bin",
    
    # Türkçe sokak jargonu
    "dalga", "kafa yapmak", "kafası güzel", "keyif yapmak", "tüttürmek",
    "çekmek", "içmek", "yakmak", "vurmak", "patlatmak", "döndürmek",
    "sarmak", "hazırlamak", "kurmak", "ayarlamak", "ayıklamak", "temizlemek"
])

# .env dosyasını yükleyin
load_dotenv()


# API Anahtarlarını Yükleme
# Constants from Config
TELEGRAM_BOT_TOKEN = BOT_CONFIG['TELEGRAM_BOT_TOKEN']
BOT_OWNER_ID = BOT_CONFIG['BOT_OWNER_ID']
DATABASE_URL = BOT_CONFIG['DATABASE_URL']
OPENAI_API_KEY = BOT_CONFIG['OPENAI_API_KEY']
MAX_MEMORY_LENGTH = BOT_CONFIG['LIMITS']['MAX_MEMORY_LENGTH']

client = AsyncOpenAI(api_key=OPENAI_API_KEY)

@lru_cache(maxsize=1000)
def normalize_text(text):
    """
    Metni normalize eder: tekrarlanan karakterleri temizler ve Türkçe karakterleri dönüştürür.
    Ayrıca metni küçük harfe çevirir ve gereksiz boşlukları kaldırır.

    Args:
        text (str): Normalizasyon yapılacak metin.

    Returns:
        str: Normalizasyon yapılmış metin.
    """
    if not text or not isinstance(text, str):
        return ""

    # Tekrarlanan karakterleri temizle (örn: "aaa" -> "a")
    normalized = re.sub(r"(.)\1+", r"\1", text)

    # Türkçe karakterleri dönüştür
    turkce_harfler = str.maketrans("İıÇçĞğÖöŞşÜü", "IiCcGgOoSsUu")
    normalized = normalized.translate(turkce_harfler)

    # Küçük harfe çevir ve gereksiz boşlukları temizle
    normalized = normalized.lower().strip()

    # Gereksiz boşlukları kaldır (örn: "a   b" -> "a b")
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized


async def get_db_connection():
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        logger.info("Veritabanına başarıyla bağlanıldı.")
        return conn
    except Exception as e:
        logger.error(f"Veritabanına bağlanırken hata oluştu: {e}")
        return None


async def release_db_connection(conn):
    """Veritabanı bağlantısını kapatır."""
    try:
        await conn.close()
    except Exception as e:
        logger.error(f"Veritabanı bağlantısı kapatılırken hata: {e}")


async def initdb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Initialize database tables for the bot
    """
    try:
        conn = await get_db_connection()
        if not conn:
            await update.message.reply_text("❌ Veritabanına bağlanılamadı!")
            return

        try:
            # Existing tables
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS words (
                    word TEXT PRIMARY KEY,
                    category TEXT NOT NULL CHECK (category IN ('WHITELIST', 'YASAK'))
                );
                """
            )
            
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS question_limits (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    question_count INTEGER DEFAULT 0,
                    last_date DATE DEFAULT CURRENT_DATE,
                    UNIQUE(user_id)
                );
                """
            )

            # New table for premium users
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS premium_users (
                    user_id BIGINT PRIMARY KEY,
                    expires_at DATE NOT NULL,
                    purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    package_type TEXT,
                    total_amount NUMERIC(10,2)
                );
                """
            )

            # New table for photo limits
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS photo_limits (
                    user_id BIGINT PRIMARY KEY,
                    daily_photos_used INTEGER DEFAULT 0,
                    last_usage_date DATE DEFAULT CURRENT_DATE
                );
                """
            )

            await update.message.reply_text(
                "✅ Veritabanı tabloları başarıyla oluşturuldu!"
            )
            logger.info("Tüm veritabanı tabloları oluşturuldu.")

        except Exception as e:
            logger.error(f"Tablo oluşturulurken hata: {e}")
            await update.message.reply_text(
                f"❌ Veritabanı tabloları oluşturulurken hata oluştu: {str(e)}"
            )
        finally:
            await release_db_connection(conn)

    except Exception as e:
        logger.error(f"Veritabanı tabloları oluşturulurken kritik hata: {e}")
        await update.message.reply_text("❌ Veritabanı işlemi başarısız oldu!")


@lru_cache(maxsize=100)
def detect_language(text: str) -> str:
    """
    Metinin dilini profesyonel ve esnek bir şekilde tespit eder.
    
    Args:
        text (str): Dili belirlenecek metin
    
    Returns:
        str: Tespit edilen dilin kodu ('turkish', 'russian', 'english' vb.)
    """
    try:
        # Deterministik sonuç için seed ayarı
        DetectorFactory.seed = 0
        
        # Boş veya çok kısa metinler için varsayılan dil
        if not text or len(text.strip()) < 2:
            return 'turkish'
        
        # Dil tespiti
        lang_code = detect(text.lower())
        
        # Kapsamlı dil eşlemesi
        language_map = {
            'tr': 'turkish',
            'en': 'english',
            'ru': 'russian',
            'es': 'spanish',
            'fr': 'french',
            'de': 'german',
            'ar': 'arabic',
            'zh-cn': 'chinese',
            'ja': 'japanese',
            'ko': 'korean',
            'it': 'italian',
            'pt': 'portuguese'
        }
        
        # Eşlenmiş dili döndür, bulunamazsa Türkçe
        return language_map.get(lang_code, 'turkish')
    
    except Exception as e:
        logger.warning(f"Dil tespiti sırasında hata: {str(e)}")
        return 'turkish'

@lru_cache(maxsize=100)
async def translate_prompt(text: str, target_lang: str) -> str:
    """
    Çevirileri önbelleğe alan gelişmiş çeviri fonksiyonu
    
    Args:
        text (str): Çevrilecek metin
        target_lang (str): Hedef dil
    
    Returns:
        str: Çevrilmiş metin
    """
    # Hedef dil İngilizce ise çevirme
    if target_lang == 'english':
        return text
    
    try:
        # Dil özelinde çeviri istemi
        language_specific_instructions = {
            'turkish': "Metni Türkçeye çevirirken kültürel referansları ve günlük konuşma dilini dikkate al.",
            'russian': "При переводе учитывайте культурные особенности и разговорный язык.",
            'spanish': "Al traducir, ten en cuenta las referencias culturales y el lenguaje coloquial.",
            'default': "Translate considering cultural context and conversational tone."
        }
        
        # Dile özgü çeviri talimatı
        language_instruction = language_specific_instructions.get(target_lang, language_specific_instructions['default'])
        
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system", 
                    "content": f"Çeviri Asistanı: {language_instruction}"
                },
                {
                    "role": "user", 
                    "content": f"Şu metni {target_lang} diline çevir:\n{text}"
                }
            ],
            temperature=0.5,
            max_tokens=1024
        )
        
        return response.choices[0].message.content.strip()
    
    except Exception as e:
        logger.error(f"Çeviri hatası: {str(e)}")

        return text

async def is_user_blocked(user_id: int):
    """Kullanıcının engellenmiş olup olmadığını kontrol eder ve engelleme bilgilerini döndürür.
    
    Args:
        user_id (int): Kontrol edilecek kullanıcının ID'si

    Returns:
        tuple: (bool, dict or None) - Kullanıcı engellenmiş mi ve engelleme bilgileri
    """
    try:
        conn = await get_db_connection()
        if not conn:
            logger.error("Veritabanına bağlanırken hata")
            return False, None
    
        async with conn.transaction():
            # Kullanıcının engel durumunu kontrol et
            block_info = await conn.fetchrow("""
                SELECT user_id, blocked_by_user_id, blocked_at, reason, block_end_time 
                FROM blocked_users WHERE user_id = $1
            """, user_id)
            
            if block_info:
                current_time = datetime.now(timezone.utc)  # timezone.utc ekledim
                
                # Engelleme süresi dolmuş mu kontrol et
                if block_info['block_end_time'] and block_info['block_end_time'] <= current_time:
                    # Süresi dolmuş engeli kaldır
                    await conn.execute("""
                        DELETE FROM blocked_users WHERE user_id = $1
                    """, user_id)
                    logger.info(f"Kullanıcı {user_id} için süre dolmuş engelleme kaldırıldı")
                    return False, None
                
                # Dictionary formatında bilgileri döndür
                block_data = dict(block_info)
                logger.info(f"Kullanıcı {user_id} engellenmiş: {block_data}")
                return True, block_data
            else:
                return False, None
    
    except Exception as e:
        logger.error(f"Kullanıcı engellenmiş mi kontrol edilirken hata: {e}")
        return False, None
    
    finally:
        if conn:
            await release_db_connection(conn)
        


async def handle_some_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    try:
        is_blocked, block_info = await is_user_blocked(user_id)
        
        if is_blocked:
            # Kullanıcı engellenmiş, engelleme bilgisini göster
            block_reason = block_info.get("reason", "Belirtilmedi")
            
            # Engelleme süresi varsa onu da göster
            block_end_time = block_info.get("block_end_time")
            if block_end_time:
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc)
                remaining_time = block_end_time - now
                remaining_days = remaining_time.days
                remaining_hours = remaining_time.seconds // 3600
                
                time_info = f"\nEngelleme süresi: {remaining_days} gün {remaining_hours} saat kaldı"
            else:
                time_info = "\nEngelleme süresi: Süresiz"
            
            # Engelleme yapan kullanıcı bilgisi
            blocked_by = ""
            if block_info.get("blocked_by_user_id"):
                blocked_by = f"\nEngelleme yapan: Admin #{block_info.get('blocked_by_user_id')}"
            
            await update.message.reply_text(f"Engellendiniz. Sebep: {block_reason}{time_info}{blocked_by}")
            logger.info(f"Engellenmiş kullanıcı {user_id} komut çalıştırmayı denedi")
            return
        
        # Kullanıcı engellenmemiş, normal komut işlemeye devam et
        # ...
        logger.info(f"Kullanıcı {user_id} komut çalıştırdı")
        
    except Exception as e:
        logger.error(f"Komut işlenirken hata: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen daha sonra tekrar deneyin.")
        return

async def check_blocked_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Engellenmiş kullanıcıları listeler ve süresi dolmuş engellemeleri kaldırır."""
    # Komutu çalıştıran kişinin bilgileri
    user_id = update.effective_user.id
    
    # Sadece yöneticilerin erişimine izin ver
    if not await is_admin(user_id):  # Asenkron fonksiyon olarak güncellendi
        await update.message.reply_text("Bu komutu kullanmak için yetkiniz yok.")
        return
    
    try:
        conn = await get_db_connection()  # Asenkron bağlantı
        if not conn:
            await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
            return
        
        async with conn.transaction():
            # Önce süresi dolmuş engellemeleri kaldır
            removed_blocks = await conn.fetch("""
                DELETE FROM blocked_users
                WHERE block_end_time IS NOT NULL AND block_end_time <= CURRENT_TIMESTAMP
                RETURNING user_id
            """)
            
            if removed_blocks:
                removed_ids = [str(row['user_id']) for row in removed_blocks]
                await update.message.reply_text(f"Süresi dolan {len(removed_blocks)} kullanıcının engeli kaldırıldı: {', '.join(removed_ids)}")
            
            # Aktif engellenen kullanıcıları listele
            blocked_users = await conn.fetch("""
                SELECT user_id, blocked_by_user_id, blocked_at, reason, block_end_time 
                FROM blocked_users 
                ORDER BY blocked_at DESC
            """)
            
            if not blocked_users:
                await update.message.reply_text("Engellenmiş kullanıcı bulunmuyor.")
                return
            
            # Engellenen kullanıcıların listesini oluştur
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            blocked_list = "Engellenmiş Kullanıcılar:\n\n"
            
            for user in blocked_users:
                user_id = user['user_id']
                blocked_by = user['blocked_by_user_id']
                blocked_time = user['blocked_at']
                reason = user['reason']
                end_time = user['block_end_time']
                
                blocked_list += f"Kullanıcı ID: {user_id}\n"
                blocked_list += f"Engelleyen: {blocked_by}\n"
                blocked_list += f"Engellenme Zamanı: {blocked_time.strftime('%Y-%m-%d %H:%M')}\n"
                
                if reason:
                    blocked_list += f"Sebep: {reason}\n"
                    
                if end_time:
                    remaining = end_time - now
                    days, seconds = remaining.days, remaining.seconds
                    hours = seconds // 3600
                    minutes = (seconds % 3600) // 60
                    
                    if days < 0 or remaining.total_seconds() < 0:
                        blocked_list += "Durum: Süresi dolmuş (bir sonraki kontrolde kaldırılacak)\n"
                    else:
                        blocked_list += f"Kalan Süre: {days} gün, {hours} saat, {minutes} dakika\n"
                else:
                    blocked_list += "Süre: Süresiz\n"
                
                blocked_list += "\n"
            
            # Mesajı gönder
            await update.message.reply_text(blocked_list)
            
    except Exception as e:
        logger.error(f"Engellenen kullanıcılar listelenirken hata: {e}")
        await update.message.reply_text("Bir hata oluştu. Lütfen tekrar deneyin.")
    
    finally:
        if 'conn' in locals() and conn:
            await release_db_connection(conn)  # Asenkron bağlantı kapatma


async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Tüm mesajları işler ve uygun fonksiyona yönlendirir.
    """
    if not update.message:
        return

    if update.message.text:
        if update.message.text.startswith('/'):
            # Komutları mevcut handler'lara bırak
            return
        elif update.message.chat.type != 'private':
            # Grup mesajlarını yoksay
            return
        else:
            # Özel mesajlarda /sor komutu olmadan da sor fonksiyonunu çağır
            await handle_sor(update, context)
    elif update.message.photo:
        # Fotoğraf işleme
        await handle_photo(update, context)
    elif update.message.reply_to_message:
        # Yanıt işleme
        await handle_reply(update, context)


async def reset_limits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Tüm kullanıcıların günlük soru, strain ve karşılaştırma haklarını sıfırlar.
    Sadece bot sahibi ve adminler kullanabilir.
    """
    user_id = update.effective_user.id
    
    # Admin kontrolü
    if not is_admin_in_db(user_id):
        await update.message.reply_text(
            "⚠️ Bu komutu sadece adminler kullanabilir!"
        )
        return

    # İşlem başladı mesajı
    status_message = await update.message.reply_text(
        "🔄 Kullanıcı hakları sıfırlanıyor..."
    )

    conn = get_database_connection()
    if not conn:
        await status_message.edit_text("❌ Veritabanına bağlanılamadı!")
        return

    try:
        with conn.cursor() as cur:
            # Tüm limit değerlerini sıfırla
            cur.execute("""
                UPDATE user_limits
                SET daily_questions = 0,
                    daily_strains = 0,
                    daily_comparisons = 0,
                    last_reset = CURRENT_DATE;
            """)
            updated_rows = cur.rowcount
            
            conn.commit()
            
            # Başarılı işlem mesajı
            success_message = (
                "✅ Kullanıcı hakları başarıyla sıfırlandı!\n\n"
                f"📊 Sıfırlama Detayları:\n"
                f"• Güncellenen kullanıcı sayısı: {updated_rows}\n\n"
                f"🕐 Sıfırlama zamanı: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            await status_message.edit_text(success_message)
            
            # Log kaydı
            logger.info(
                f"Kullanıcı hakları sıfırlandı - "
                f"Admin: {user_id}, "
                f"Güncellenen kullanıcılar: {updated_rows}"
            )

    except Exception as e:
        # Hata detaylarını logla
        logger.error(f"Hakları sıfırlarken hata: {e}")
        logger.error(f"Hata detayları: {traceback.format_exc()}")
        
        # Kullanıcıya hata mesajı
        error_message = (
            "❌ Haklar sıfırlanırken bir hata oluştu!\n\n"
            f"Hata detayı: {str(e)}\n\n"
            "Lütfen daha sonra tekrar deneyin veya sistem yöneticisine başvurun."
        )
        await status_message.edit_text(error_message)
        
    finally:
        # Her durumda bağlantıyı kapat
        conn.close()


async def check_question_limit(user_id: int) -> bool:
    """Kullanıcının günlük soru limitini kontrol eder."""
    # Admin kontrolü
    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):
        return True

    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        return False

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT daily_questions
                FROM user_limits
                WHERE user_id = %s
            """, (user_id,))
            result = cur.fetchone()

            if result:
                current_count = result[0]
                if current_count >= BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']:
                    return False
                else:
                    cur.execute("""
                        UPDATE user_limits
                        SET daily_questions = daily_questions + 1
                        WHERE user_id = %s
                    """, (user_id,))
            else:
                cur.execute("""
                    INSERT INTO user_limits (user_id, daily_questions)
                    VALUES (%s, 1)
                """, (user_id,))

            conn.commit()
            return True

    except Exception as e:
        logger.error(f"Soru limiti kontrolünde hata: {e}")
        return False
    finally:
        conn.close()


def get_remaining_questions(user_id: int) -> int:
    """Kullanıcının kalan soru hakkını döndürür."""
    # Admin kontrolü
    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):
        return 999

    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanı bağlantısı kurulamadı")
        return BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT daily_questions 
                FROM user_limits
                WHERE user_id = %s
            """, (user_id,))
            
            result = cur.fetchone()
            
            if result:
                used_questions = result[0]
                return max(0, BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT'] - used_questions)
            else:
                return BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']

    except Exception as e:
        logger.error(f"Kalan soru hakkı kontrolünde hata: {e}")
        return BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']
    finally:
        conn.close()


async def process_chatgpt_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_message = update.message.text
        user_id = update.message.from_user.id

        # Konuşma hafızasını yönet
        global_manager.manage_conversation_memory(user_id, {
            "role": "user", 
            "content": user_message
        })

        # Prompt oluştur (bu kısmı ihtiyacınıza göre özelleştirebilirsiniz)
        prompt = "Sen bir AI asistanısın. Kullanıcının sorularına yardımcı ol."

        # ChatGPT yanıt oluşturma
        bot_reply = await generate_gpt_response(prompt, user_message)
        if bot_reply:
            # Yanıtı hafızaya ekle
            global_manager.manage_conversation_memory(user_id, {
                "role": "assistant", 
                "content": bot_reply
            })
            await update.message.reply_text(bot_reply)

    except Exception as e:
        logger.error(f"ChatGPT mesaj işleme sırasında hata oluştu: {e}")


def clean_strain_name(name):
    """Strain adını URL-friendly formata çevirir"""
    # Küçük harfe çevir
    cleaned = name.lower()
    # Boşlukları tire ile değiştir
    cleaned = cleaned.replace(" ", "-")
    # Özel karakterleri kaldır
    cleaned = re.sub(r"[^a-z0-9-]", "", cleaned)
    # Çoklu tireleri tekli tireye çevir
    cleaned = re.sub(r"-+", "-", cleaned)
    # Baştaki ve sondaki tireleri kaldır
    cleaned = cleaned.strip("-")
    return cleaned


def is_valid_percentage(value):
    """THC/CBD değerlerinin geçerli yüzde formatında olup olmadığını kontrol eder"""
    try:
        if not value:
            return False
        value = value.replace("%", "").strip()
        float(value)
        return True
    except:
        return False


def calculate_similarity(str1, str2):
    # Örnek bir benzerlik hesaplama
    from difflib import SequenceMatcher

    return SequenceMatcher(None, str1, str2).ratio() * 100


# Modern strainler için özel kontrol fonksiyonu ekleyelim
def is_modern_strain(strain_name):
    """Modern strain'leri belirler (2020+ yeni çıkan strainler)"""
    modern_keywords = ["future", "baby", "cake", "runtz", "gelato", "cookies"]
    return any(keyword in strain_name.lower() for keyword in modern_keywords)


async def try_different_variations(search_term):
    """Strain adının farklı varyasyonlarını dener"""
    variations = {search_term}  # Set kullanarak tekrarları önlüyoruz

    # Orijinal kelimeyi ekle
    base_term = search_term.lower().strip()
    variations.add(base_term)

    # Tire ve alt çizgi varyasyonları
    variations.add(base_term.replace(" ", "-"))
    variations.add(base_term.replace(" ", "_"))
    variations.add(base_term.replace("-", " "))
    variations.add(base_term.replace("_", " "))

    # OG varyasyonları
    if "og" in base_term.lower():
        variations.add(base_term.replace("og", "o.g."))
        variations.add(base_term.replace("o.g.", "og"))

    # Sayı varyasyonları
    number_words = {
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "zero": "0",
    }

    for word, number in number_words.items():
        if word in base_term:
            variations.add(base_term.replace(word, number))
        if number in base_term:
            variations.add(base_term.replace(number, word))

    # Yaygın kısaltmalar
    abbreviations = {
        "purple": "purp",
        "kush": "k",
        "diesel": "dsl",
        "cookies": "cookiez",
    }

    for full, abbr in abbreviations.items():
        if full in base_term:
            variations.add(base_term.replace(full, abbr))
        if abbr in base_term:
            variations.add(base_term.replace(abbr, full))

    return list(variations)


async def fetch_strain_details(search_term):
    try:
        # Leafly üzerinden veri çekme
        leafly_data = await fetch_strain_details_from_leafly(search_term)

        if leafly_data:
            logger.info("Leafly'den veri başarıyla alındı.")

            # Cannaconnection'dan eksik verileri tamamlama
            canna_data = None
            if (
                not leafly_data.get("parents")
                or leafly_data["parents"] == "Bilinmiyor"
                or not is_valid_percentage(leafly_data.get("thc", ""))
                or not is_valid_percentage(leafly_data.get("cbd", ""))
            ):
                canna_data = await fetch_strain_details_from_finder(search_term)
                logger.info("Eksik veriler için Cannaconnection'dan veri alınıyor...")

            # Verileri birleştir
            if canna_data:
                if (
                    not leafly_data.get("parents")
                    or leafly_data["parents"] == "Bilinmiyor"
                ):
                    leafly_data["parents"] = canna_data.get("parents", "Bilinmiyor")
                    
                if not is_valid_percentage(leafly_data.get("thc", "")):
                    leafly_data["thc"] = canna_data.get("thc", "")
                    
                if not is_valid_percentage(leafly_data.get("cbd", "")):
                    leafly_data["cbd"] = canna_data.get("cbd", "")

            leafly_data["source"] = "Leafly+Cannaconnection"
            return leafly_data

        # Leafly'de sonuç bulunamadıysa Cannaconnection'dan veri çek
        logger.warning(
            "Leafly'de veri bulunamadı, Cannaconnection üzerinden arama yapılıyor."
        )
        canna_data = await fetch_strain_details_from_finder(search_term)
        if canna_data:
            canna_data["source"] = "Cannaconnection"
            return canna_data

        logger.warning(f"Hiçbir kaynaktan veri bulunamadı: {search_term}")
        return None

    except Exception as e:
        logger.exception(f"Strain verisi birleştirme hatası: {e}")
        return None


async def fetch_strain_details_from_leafly(search_term):
    try:
        logger.debug(f"Strain arama başladı: {search_term}")
        variations = await try_different_variations(search_term)
        logger.info(f"Denenen varyasyonlar: {variations}")

        scraper = cloudscraper.create_scraper(
            browser={"browser": "chrome", "platform": "windows", "mobile": False}
        )

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        }

        for variation in variations:
            try:
                # 1. Direct URL attempt
                strain_url = (
                    f"https://www.leafly.com/strains/{clean_strain_name(variation)}"
                )
                response = scraper.get(strain_url, headers=headers)

                if response.status_code != 200:
                    # 2. Search if direct URL fails
                    search_url = (
                        f"https://www.leafly.com/search?q={variation.replace(' ', '+')}"
                    )
                    search_response = scraper.get(search_url, headers=headers)

                    if search_response.status_code == 200:
                        search_soup = BeautifulSoup(search_response.text, "html.parser")

                        # Try new selectors
                        search_results = search_soup.find_all(
                            "a", {"data-testid": "strain-card"}
                        )
                        if not search_results:
                            search_results = search_soup.find_all(
                                "a", {"data-testid": "search-suggestion"}
                            )

                        # Find strain URL
                        for result in search_results:
                            if "strains" in result.get("href", ""):
                                strain_url = urljoin(
                                    "https://www.leafly.com", result["href"]
                                )
                                response = scraper.get(strain_url, headers=headers)
                                break

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "html.parser")

                    # Find main title
                    strain_title = soup.find("h1", {"data-testid": "strain-name"})
                    if not strain_title:
                        strain_title = soup.find("h1")

                    real_strain_name = None
                    if strain_title:
                        real_strain_name = strain_title.get_text().strip()

                    # Extract from URL if title not found
                    if not real_strain_name:
                        try:
                            path_parts = response.url.split("/")
                            if "strains" in path_parts:
                                strain_index = path_parts.index("strains") + 1
                                if strain_index < len(path_parts):
                                    real_strain_name = (
                                        path_parts[strain_index]
                                        .replace("-", " ")
                                        .title()
                                    )
                        except:
                            real_strain_name = search_term

                    strain_data = {
                        "name": real_strain_name or search_term,
                        "genetics": "",
                        "parents": "Bilinmiyor",
                        "thc": "",
                        "cbd": "",
                        "flavors": [],
                        "effects": [],
                        "helps_with": [],
                        "negatives": [],
                        "image_url": None,
                    }

                    # Extract parents information from specific div
                    description_container = soup.find(
                        "div", {"data-testid": "strain-description-container"}
                    )
                    if not description_container:
                        # Alternatif seçicilerle tekrar dene
                        description_container = soup.find(
                            "div", {"class": "strain-description"}
                        )
                        if not description_container:
                            logger.warning(
                                "Description container bulunamadı. Ebeveyn bilgisi çekilemiyor."
                            )
                    else:
                        description_text = description_container.get_text().lower()
                        if not description_text:
                            logger.warning("Description text boş döndü.")

                        # Use original regex patterns
                        patterns = [
                            r"cross(?:ed)? with ([^.;]+)",
                            r"cross between ([^.;]+)",
                            r"combines ([^.;]+) with ([^.;]+)",
                            r"mixes ([^.;]+) with ([^.;]+)",
                            r"union of ([^.;]+) and ([^.;]+)",
                            r"phenotype of ([^.;]+) x ([^.;]+)",
                            r"crossing ([^.;]+) and ([^.;]+)",
                            r"crossing ([^.;]+) with ([^.;]+)",
                            r"cross(?:ed)? ([^.;]+) and ([^.;]+)",
                            r"made by crossing ([^.;]+) and ([^.;]+)",
                            r"cross(?:ed)? ([^.;]+) x ([^.;]+)",
                            r"hybrid of ([^.;]+) and ([^.;]+)",
                            r"genetic cross of ([^.;]+) and ([^.;]+)",
                            r"genetic mix of ([^.;]+) and ([^.;]+)",
                            r"combination of ([^.;]+) and ([^.;]+)",
                            r"blend of ([^.;]+) and ([^.;]+)",
                            r"fusion of ([^.;]+) and ([^.;]+)",
                            r"parent(?:s)? ([^.;]+) x ([^.;]+)",
                            r"parent(?:s)? ([^.;]+) and ([^.;]+)",
                            r"genotype of ([^.;]+) and ([^.;]+)",
                            r"genotype ([^.;]+) x ([^.;]+)",
                            r"cross of ([^.;]+) and ([^.;]+)",
                            r"result of crossing ([^.;]+) and ([^.;]+)",
                            r"hybrid between ([^.;]+) and ([^.;]+)",
                            r"union between ([^.;]+) and ([^.;]+)",
                            r"created by combining ([^.;]+) and ([^.;]+)",
                            r"result of combining ([^.;]+) with ([^.;]+)",
                            r"derived from ([^.;]+) and ([^.;]+)",
                            r"created by crossing ([^.;]+) with ([^.;]+)",
                            r"genetic blend of ([^.;]+) and ([^.;]+)",
                            r"product of crossing ([^.;]+) with ([^.;]+)",
                            r"crossing genetics from ([^.;]+) and ([^.;]+)",
                            r"resulting from crossing ([^.;]+) with ([^.;]+)",
                            r"resulting from a mix of ([^.;]+) and ([^.;]+)",
                            r"a combination of ([^.;]+) x ([^.;]+)",
                            r"combines the genetics of ([^.;]+) and ([^.;]+)",
                            r"mix of genetics from ([^.;]+) and ([^.;]+)",
                            r"produced by blending ([^.;]+) with ([^.;]+)",
                            r"the offspring of ([^.;]+) and ([^.;]+)",
                            r"descended from ([^.;]+) and ([^.;]+)",
                            r"created through crossing ([^.;]+) and ([^.;]+)",
                            r"genetically combined from ([^.;]+) and ([^.;]+)",
                            r"crossbred from ([^.;]+) and ([^.;]+)",
                            r"offspring of ([^.;]+) crossed with ([^.;]+)",
                            r"result of hybridizing ([^.;]+) with ([^.;]+)",
                            r"hybrid created by combining ([^.;]+) and ([^.;]+)",
                            r"combines features of ([^.;]+) and ([^.;]+)",
                            r"cross-germination of ([^.;]+) and ([^.;]+)",
                            r"descended through ([^.;]+) and ([^.;]+)",
                        ]

                        # Add new comprehensive pattern
                        parent_pattern = (
                            r"(?:(?:cross|hybrid|combination|genetic mix|blend|union|parents|crossing) "
                            r"(?:(?:[^,;.]+, )*[^,;.]+(?: and | x )[^,;.]+(?:, | and | x |)))"
                        )
                        patterns.append(parent_pattern)

                        matches = []
                        for pattern in patterns:
                            matches.extend(re.findall(pattern, description_text))

                        if matches:
                            # Eşleşmeleri temizleme ve düzenleme
                            parents = []
                            for match in matches:
                                if isinstance(match, tuple):
                                    parents.extend(match)
                                else:
                                    parents.append(match)
                            unique_parents = list(dict.fromkeys(parents))
                            strain_data["parents"] = ", ".join(unique_parents).title()

                    # Genetics information
                    genetics_text = soup.get_text().lower()
                    genetics_indicators = {
                        "sativa dominant": "Sativa-dominant",
                        "indica dominant": "Indica-dominant",
                        "hybrid": "Hybrid",
                        "balanced hybrid": "Balanced Hybrid",
                    }

                    for indicator, genetic_type in genetics_indicators.items():
                        if indicator in genetics_text:
                            strain_data["genetics"] = genetic_type
                            break

                    if not strain_data["genetics"]:
                        if "sativa" in genetics_text and "indica" in genetics_text:
                            strain_data["genetics"] = "Hybrid"
                        elif "sativa" in genetics_text:
                            strain_data["genetics"] = "Sativa-dominant"
                        elif "indica" in genetics_text:
                            strain_data["genetics"] = "Indica-dominant"
                        else:
                            strain_data["genetics"] = "Hybrid"

                    # THC/CBD values
                    cannabinoid_elements = soup.find_all(
                        "span", {"class": lambda x: x and "font-bold" in x}
                    )
                    for element in cannabinoid_elements:
                        text = element.get_text().lower()
                        if "thc" in text and not strain_data["thc"]:
                            strain_data["thc"] = text.split("thc")[-1].strip()
                        elif "cbd" in text and not strain_data["cbd"]:
                            strain_data["cbd"] = text.split("cbd")[-1].strip()

                    # Get from ChatGPT if values not found
                    if not strain_data["thc"] or not strain_data["cbd"]:
                        thc_value, cbd_value = await get_thc_cbd_from_chatgpt(variation)
                        if not strain_data["thc"]:
                            strain_data["thc"] = thc_value
                        if not strain_data["cbd"]:
                            strain_data["cbd"] = cbd_value

                    # Check for flavors
                    text_content = soup.get_text().lower()
                    found_flavors = []
                    for eng_flavor in FLAVOR_TRANSLATIONS.keys():
                        if eng_flavor.lower().replace("_", " ") in text_content:
                            found_flavors.append(FLAVOR_TRANSLATIONS[eng_flavor])
                    strain_data["flavors"] = found_flavors[:5]

                    # Check for effects
                    found_effects = []
                    for eng_effect in EFFECT_TRANSLATIONS.keys():
                        if eng_effect.lower() in text_content:
                            found_effects.append(EFFECT_TRANSLATIONS[eng_effect])
                    strain_data["effects"] = found_effects[:5]

                    # Check for helps_with
                    found_helps = []
                    for eng_help in HELPS_WITH_TRANSLATIONS.keys():
                        if eng_help.lower().replace("_", " ") in text_content:
                            found_helps.append(HELPS_WITH_TRANSLATIONS[eng_help])
                    strain_data["helps_with"] = found_helps[:5]

                    # Check for negatives
                    found_negatives = []
                    for eng_negative in NEGATIVE_TRANSLATIONS.keys():
                        if eng_negative.lower() in text_content:
                            found_negatives.append(NEGATIVE_TRANSLATIONS[eng_negative])
                    strain_data["negatives"] = found_negatives[:3]

                    # Image URL extraction
                    image_selectors = [
                        "div[data-testid='strain-gallery'] img",
                        "picture[data-testid='image-picture-element'] img",
                        "div.strain-gallery img",
                        "img[alt*='strain']",
                        "div.strain-hero-media img",
                    ]

                    for selector in image_selectors:
                        image = soup.select_one(selector)
                        if image:
                            if image.get("srcset"):
                                srcset = image["srcset"].split(",")[0]
                                image_url = srcset.split(" ")[0]
                                if image_url:
                                    if image_url.startswith("//"):
                                        image_url = f"https:{image_url}"
                                    strain_data["image_url"] = image_url
                                    break
                            elif image.get("src"):
                                image_url = image["src"]
                                if image_url.startswith("//"):
                                    image_url = f"https:{image_url}"
                                strain_data["image_url"] = image_url
                                break

                    if not strain_data["image_url"]:
                        picture_element = soup.find(
                            "picture", {"data-testid": "image-picture-element"}
                        )
                        if picture_element:
                            img_tag = picture_element.find("img")
                            if img_tag:
                                if img_tag.get("srcset"):
                                    srcset = img_tag["srcset"].split(",")[0]
                                    image_url = srcset.split(" ")[0]
                                    if image_url.startswith("//"):
                                        image_url = f"https:{image_url}"
                                    strain_data["image_url"] = image_url
                                elif img_tag.get("src"):
                                    image_url = img_tag["src"]
                                    if image_url.startswith("//"):
                                        image_url = f"https:{image_url}"
                                    strain_data["image_url"] = image_url

                    if not strain_data["image_url"]:
                        strain_data["image_url"] = (
                            "https://images.leafly.com/flower-images/defaults/red-orange-amber/strain-2.png"
                        )

                    return strain_data

            except Exception as e:
                logger.debug(f"Varyasyon {variation} için hata: {e}")
                continue

        logger.warning(f"Hiçbir varyasyon sonuç vermedi: {search_term}")
        return None

    except Exception as e:
        logger.exception(f"Strain verisi çekilirken hata: {e}")
        return None


async def fetch_strain_details_from_finder(search_term):
    """Cannaconnection'dan strain bilgilerini çeker"""
    try:
        variations = await try_different_variations(search_term)
        logger.info(f"Cannaconnection'da denenen varyasyonlar: {variations}")

        best_match = None
        highest_similarity = 0

        for variation in variations:
            url = "https://www.cannaconnection.com/strainfinder"
            data = {
                "productsSearchSubmit": "1",
                "ajax": "1",
                "product_search": variation,
            }
            headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Requested-With": "XMLHttpRequest",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data, headers=headers) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, "html.parser")

                        strains = soup.select(".ajax_block_product")
                        for strain in strains:
                            strain_name = strain.select_one("h3").text.strip()
                            similarity = calculate_similarity(variation, strain_name)

                            if similarity > highest_similarity:
                                highest_similarity = similarity
                                strain_url = strain.get("href")
                                best_match = {"name": strain_name, "url": strain_url}

                        if best_match and highest_similarity > 70:
                            async with session.get(
                                best_match["url"]
                            ) as detail_response:
                                if detail_response.status == 200:
                                    detail_html = await detail_response.text()
                                    detail_soup = BeautifulSoup(
                                        detail_html, "html.parser"
                                    )

                                    data_sheet = detail_soup.select_one(".data-sheet")
                                    image_element = detail_soup.select_one(
                                        ".item-image"
                                    )

                                    strain_data = {
                                        "name": best_match["name"],
                                        "image_url": (
                                            image_element["src"]
                                            if image_element
                                            else None
                                        ),
                                        "genetics": "",
                                        "parents": "",  # Yeni eklenen alan
                                        "thc": "",
                                        "cbd": "",
                                        "flavors": [],
                                        "effects": [],
                                    }

                                    # Genetik bilgisi
                                    genetics_element = data_sheet.select_one(
                                        ".feature-wrapper:has(.feature-title:contains('Genetics')) .feature-value"
                                    )
                                    if genetics_element:
                                        strain_data["genetics"] = (
                                            genetics_element.text.strip()
                                        )

                                    # Parents bilgisi
                                    parents_element = data_sheet.select_one(
                                        ".feature-wrapper:has(.feature-title:contains('Parents')) .feature-value"
                                    )
                                    if parents_element:
                                        strain_data["parents"] = (
                                            parents_element.text.strip()
                                        )
                                    logger.info(
                                        f"Parents bilgisi: {strain_data['parents']}"
                                    )  # Parents bilgisini logla

                                    # THC ve CBD değerleri
                                    thc_element = data_sheet.select_one(
                                        ".feature-wrapper:has(.feature-title:contains('THC')) .feature-value"
                                    )
                                    cbd_element = data_sheet.select_one(
                                        ".feature-wrapper:has(.feature-title:contains('CBD')) .feature-value"
                                    )

                                    if thc_element:
                                        strain_data["thc"] = thc_element.text.strip()
                                    if cbd_element:
                                        strain_data["cbd"] = cbd_element.text.strip()

                                    # THC/CBD değerleri geçerli değilse ChatGPT'den al
                                    if not is_valid_percentage(
                                        strain_data["thc"]
                                    ) or not is_valid_percentage(strain_data["cbd"]):
                                        thc_value, cbd_value = (
                                            await get_thc_cbd_from_chatgpt(variation)
                                        )
                                        if not is_valid_percentage(strain_data["thc"]):
                                            strain_data["thc"] = thc_value
                                        if not is_valid_percentage(strain_data["cbd"]):
                                            strain_data["cbd"] = cbd_value

                                    # Aromalar
                                    flavor_elements = data_sheet.select(
                                        ".multifeature-wrapper:has(.feature-title:contains('Smell')) .feature-value"
                                    )
                                    strain_data["flavors"] = [
                                        f.text.strip() for f in flavor_elements
                                    ]

                                    # Etkiler
                                    effect_elements = data_sheet.select(
                                        ".multifeature-wrapper:has(.feature-title:contains('Effect')) .feature-value"
                                    )
                                    strain_data["effects"] = [
                                        e.text.strip() for e in effect_elements
                                    ]

                                    return strain_data

        logger.info(f"Cannaconnection'da sonuç bulunamadı: {search_term}")
        return None

    except Exception as e:
        logger.error(f"Cannaconnection strain arama hatası: {e}")
        return None


async def get_strain_info_from_chatgpt(strain_name):
    try:
        prompt = f"""
        '{strain_name}' cannabis strain'i hakkında bilgi ver.
        Yanıtı şu formatta ver:
        
        Genetics: [Sativa-dominant/Indica-dominant/Hybrid]
        THC: [percentage range]
        CBD: [percentage range]
        Flavors: [en yaygın 5 aroma]
        Effects: [en yaygın 5 etki]
        Helps with: [en yaygın 5 tıbbi fayda]
        Negatives: [en yaygın 3 yan etki]
        """

        response = await asyncio.to_thread(
            lambda: client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.6,
                max_tokens=300,
            )
        )

        content = response.choices[0].message.content.strip()

        # Yanıtı parse et
        lines = content.split("\n")
        strain_data = {
            "name": strain_name,
            "genetics": "",
            "thc": "",
            "cbd": "",
            "flavors": [],
            "effects": [],
            "helps_with": [],  # Yeni eklenen alan
            "negatives": [],  # Yeni eklenen alan
        }

        for line in lines:
            if "Genetics:" in line:
                strain_data["genetics"] = line.split("Genetics:")[1].strip()
            elif "THC:" in line:
                strain_data["thc"] = line.split("THC:")[1].strip()
            elif "CBD:" in line:
                strain_data["cbd"] = line.split("CBD:")[1].strip()
            elif "Flavors:" in line:
                flavors = line.split("Flavors:")[1].strip().split(",")
                strain_data["flavors"] = [f.strip() for f in flavors if f.strip()]
            elif "Effects:" in line:
                effects = line.split("Effects:")[1].strip().split(",")
                strain_data["effects"] = [e.strip() for e in effects if e.strip()]
            elif "Helps with:" in line:
                helps = line.split("Helps with:")[1].strip().split(",")
                strain_data["helps_with"] = [h.strip() for h in helps if h.strip()]
            elif "Negatives:" in line:
                negatives = line.split("Negatives:")[1].strip().split(",")
                strain_data["negatives"] = [n.strip() for n in negatives if n.strip()]

        return strain_data

    except Exception as e:
        logger.error(f"ChatGPT strain bilgisi alma hatası: {e}")
        return {
            "name": strain_name,
            "genetics": "Hybrid",
            "thc": "18-20%",
            "cbd": "0.1-0.3%",
            "flavors": ["Bilinmiyor"],
            "effects": ["Bilinmiyor"],
            "helps_with": ["Bilinmiyor"],
            "negatives": ["Bilinmiyor"],
        }

    except Exception as e:
        logger.error(f"Hata: {e}")
        return None


async def get_thc_cbd_from_chatgpt(strain_name):
    try:
        if not client:
            client = AsyncOpenAI(api_key=OPENAI_API_KEY)
            if not OPENAI_API_KEY:
                logger.error("OPENAI_API_KEY bulunamadı")
                return "18-20% ", "0.2-0.4% "

        prompt = f"""
        '{strain_name}' cannabis strain'i için THC ve CBD değerlerini belirle.
        
        Strain sınıflandırması (dar ve gerçekçi aralıklar):
        1. Güçlü Sativa-dominant (örn: Thai, Durban Poison):
           THC: 22-24%, CBD: 0.1-0.3%
           
        2. Orta Sativa-dominant (örn: Sour Diesel, Jack Herer):
           THC: 18-20%, CBD: 0.2-0.4%
           
        3. Güçlü Indica-dominant (örn: Northern Lights, Purple Kush):
           THC: 20-22%, CBD: 0.3-0.5%
           
        4. Orta Indica-dominant (örn: Bubba Kush, Granddaddy Purple):
           THC: 17-19%, CBD: 0.4-0.6%
           
        5. Dengeli Hybrid (örn: Blue Dream, OG Kush):
           THC: 18-20%, CBD: 0.2-0.4%
           
        6. CBD-zengin (örn: Charlotte's Web, ACDC):
           THC: 7-9%, CBD: 12-14%

        Önemli: Her kategori için maksimum 2-3 puanlık THC aralığı ve 0.2-0.3 puanlık CBD aralığı kullan.
        Strain'in adını ve olası genetik yapısını analiz et.
        En yakın kategoriyi seç ve o aralıktan gerçekçi değerler ver.

        Yanıtı sadece bu formatta ver:
        THC: [dar-aralık]% 
        CBD: [dar-aralık]% 
        """

        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "Sen bir cannabis laboratuvar uzmanısın. Strain'lerin kimyasal profillerini ve genetik özelliklerini hassas şekilde analiz edebilirsin.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=100,
            temperature=0.3,
        )

        gpt_response = response.choices[0].message.content.strip().split("\n")

        if len(gpt_response) >= 2:
            thc = gpt_response[0].replace("THC: ", "").strip()
            cbd = gpt_response[1].replace("CBD: ", "").strip()

            if "%" in thc and "%" in cbd:
                logger.info(f"ChatGPT yanıtı: THC={thc}, CBD={cbd}")
                return thc, cbd

        logger.error(f"Geçersiz ChatGPT yanıtı: {gpt_response}")
        return "18-20% ", "0.2-0.4% "

    except Exception as e:
        logger.error(f"ChatGPT THC/CBD sorgusu hatası: {e}")
        return "18-20% ", "0.2-0.4% "


def format_strain_info(strain_data):
    formatted_text = f"🌿 {strain_data['name']}\n\n"

    # Genetik
    if strain_data["genetics"]:
        formatted_text += f"👥 Genetik: {strain_data['genetics']}\n"

    # THC ve CBD
    if strain_data["thc"]:
        formatted_text += f"💊 THC: {strain_data['thc']}\n"
    if strain_data["cbd"]:
        formatted_text += f"💊 CBD: {strain_data['cbd']}\n"

    formatted_text += "\n"

    # Aromalar
    if strain_data["flavors"]:
        formatted_text += f"👃 Aromalar: {', '.join(strain_data['flavors'])}\n"

    # Etkiler
    if strain_data["effects"]:
        formatted_text += f"✨ Etkiler: {', '.join(strain_data['effects'])}\n"

    formatted_text += "\n"

    # Yardımcı olduğu durumlar
    if strain_data["helps_with"]:
        formatted_text += (
            f"🏥 Yardımcı Olduğu Durumlar: {', '.join(strain_data['helps_with'])}\n"
        )

    # Yan etkiler
    if strain_data["negatives"]:
        formatted_text += (
            f"⚠️ Olası Yan Etkiler: {', '.join(strain_data['negatives'])}\n"
        )

    # Kaynak bilgisi
    formatted_text += f"\nKaynak: {strain_data['source']}"

    return formatted_text


async def translate_strain_info(data):
    try:
        if not data:
            return None

        prompt = f"""
        Bu cannabis strain bilgilerini Türkçeye çevir. Sadece çevirileri ver:

        Genetics: {data.get('genetics', '')}
        Flavors: {', '.join(data.get('flavors', []))}
        Effects: {', '.join(data.get('effects', []))}

        Önemli:
        1. Sadece çeviriyi ver
        2. Cannabis terminolojisine uygun çeviri yap
        3. Strain isimleri aynen kalsın
        4. THC/CBD değerlerini çevirme
        """

        response = await asyncio.to_thread(
            lambda: client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
            )
        )

        translations = response.choices[0].message.content.strip().split("\n")

        translated_data = {
            "name": data.get("name", ""),
            "genetics": translations[0].replace("Genetics: ", "").strip(),
            "thc": data.get("thc", ""),
            "cbd": data.get("cbd", ""),
            "flavors": [
                f.strip() for f in translations[1].replace("Flavors: ", "").split(",")
            ],
            "effects": [
                e.strip() for e in translations[2].replace("Effects: ", "").split(",")
            ],
            "image_url": data.get("image_url", None),
        }

        return translated_data

    except Exception as e:
        logger.error(f"ChatGPT çeviri hatası: {e}")
        return data

async def send_error_notification(error_message):
    """
    Hata bildirimini bot sahibine veya belirlenmiş bir hata log kanalına gönderir.
    """
    try:
        bot_owner_id = BOT_CONFIG['BOT_OWNER_ID']
        warn_group_id = BOT_CONFIG['WARN_GROUP_ID']
        bot_token = BOT_CONFIG['TELEGRAM_BOT_TOKEN']

        error_notification = (
            f"🚨 Bot Hata Bildirimi 🚨\n"
            f"Bot başlatma sırasında bir hata oluştu:\n"
            f"{error_message}"
        )

        bot = Bot(token=bot_token)

        # Önce bot sahibine göndermeyi dene
        try:
            await bot.send_message(chat_id=bot_owner_id, text=error_notification)
            logger.info(f"Hata bildirimi bot sahibine gönderildi: {bot_owner_id}")
        except Exception as e:
            logger.error(f"Bot sahibine hata bildirimi gönderilirken hata oluştu: {e}")

        # Ardından uyarı grubuna göndermeyi dene
        try:
            await bot.send_message(chat_id=warn_group_id, text=error_notification)
            logger.info(f"Hata bildirimi uyarı grubuna gönderildi: {warn_group_id}")
        except Exception as e:
            logger.error(f"Uyarı grubuna hata bildirimi gönderilirken hata oluştu: {e}")

    except Exception as e:
        logger.error(f"Hata bildirimi gönderilirken genel bir hata oluştu: {e}")

    finally:
        # Bot nesnesini kapat
        if 'bot' in locals():
            await bot.close()

async def record_joint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kullanıcının içtiği jointi kaydeder ve sayacı günceller."""
    user_id = update.effective_user.id
    username = update.effective_user.username
    first_name = update.effective_user.first_name
    today = date.today()

    # Kullanıcının engellenip engellenmediğini kontrol et
    is_blocked, block_info = await is_user_blocked(user_id)
    if is_blocked:
        block_reason = block_info.get("reason", "Belirtilmedi")
        await update.message.reply_text(f"⛔ Üzgünüm, engellendiğiniz için bu komutu kullanamazsınız. Sebep: {block_reason}")
        return

    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Üzgünüm, veritabanına bağlanırken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
        return

    try:
        with conn.cursor() as cur:
            # Kullanıcı kaydını kontrol et
            cur.execute("""
                SELECT daily_count, total_count, last_usage_date
                FROM joint_tracker 
                WHERE user_id = %s
            """, (user_id,))
            user_data = cur.fetchone()
            
            # global_stats tablosunu kontrol et, yoksa oluştur
            cur.execute("""
                CREATE TABLE IF NOT EXISTS global_stats (
                    key VARCHAR(50) PRIMARY KEY,
                    value INTEGER DEFAULT 0
                )
            """)
            conn.commit()
            
            # Toplam joint sayısını al
            cur.execute("""
                SELECT value FROM global_stats WHERE key = 'total_joints'
            """)
            total_joints_data = cur.fetchone()
            total_joints = total_joints_data[0] if total_joints_data else 0

            if user_data:
                daily_count = user_data[0]
                total_count = user_data[1]
                last_usage_date = user_data[2]

                # Yeni gün başladı mı?
                if last_usage_date != today:
                    daily_count = 1  # Yeni gün, sayaç sıfırlanır
                else:
                    daily_count += 1  # Aynı gün, sayaç artırılır

                # Güncellenmiş verileri kaydet
                cur.execute("""
                    UPDATE joint_tracker
                    SET daily_count = %s,
                        total_count = total_count + 1,
                        last_usage_date = %s
                    WHERE user_id = %s
                """, (daily_count, today, user_id))
            else:
                # Yeni kullanıcı ekleniyor
                cur.execute("""
                    INSERT INTO joint_tracker (user_id, username, first_name, daily_count, total_count, last_usage_date)
                    VALUES (%s, %s, %s, 1, 1, %s)
                """, (user_id, username, first_name, today))
                daily_count = 1

            # Global joint sayısını arttır
            if total_joints_data:
                cur.execute("""
                    UPDATE global_stats 
                    SET value = value + 1 
                    WHERE key = 'total_joints'
                """)
            else:
                cur.execute("""
                    INSERT INTO global_stats (key, value)
                    VALUES ('total_joints', 1)
                """)

            conn.commit()

            # Kullanıcıya güncel sayacı göster
            user_display_name = first_name or username or "Dostum"
            response = f"Hey {user_display_name}! Bugün içtiğin joint sayısı: {daily_count}"
            await update.message.reply_text(response)

    except Exception as e:
        logger.error(f"Joint kaydederken hata: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen daha sonra tekrar deneyin.")
        conn.rollback()

    finally:
        conn.close()

async def get_user_info(context, user_id):
    """Kullanıcı bilgisini döndürür (adı veya kullanıcı adı)"""
    try:
        # Önce context'den kullanıcıyı almayı dene
        user = await context.bot.get_chat(user_id)
        if user.first_name:
            return user.first_name
        elif user.username:
            return user.username
        else:
            return f"Kullanıcı {user_id}"
    except Exception:
        # Veritabanından kullanıcı bilgisini almayı dene
        conn = get_database_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT first_name, username FROM users WHERE user_id = %s", (user_id,))
                result = cur.fetchone()
                if result:
                    first_name, username = result
                    if first_name:
                        return first_name
                    elif username:
                        return username
                return f"Kullanıcı {user_id}"
        except Exception as e:
            logger.error(f"Kullanıcı bilgisi alınırken hata: {e}")
            return f"Kullanıcı {user_id}"
        finally:
            conn.close()

async def show_all_joints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = get_database_connection()
    try:
        with conn.cursor() as cur:
            # Bugünkü en çok joint içen kullanıcılar (Top 10)
            cur.execute("""
                SELECT user_id, daily_count 
                FROM joint_tracker 
                WHERE daily_count > 0
                ORDER BY daily_count DESC 
                LIMIT 10
            """)
            today_top_users = cur.fetchall()
            
            # Tüm zamanlardaki en çok joint içen kullanıcılar (Top 20)
            cur.execute("""
                SELECT user_id, total_count 
                FROM joint_tracker 
                ORDER BY total_count DESC 
                LIMIT 20
            """)
            all_time_top_users = cur.fetchall()
            
            # Bugüne kadar içilen toplam joint sayısı from global_stats
            cur.execute("SELECT value FROM global_stats WHERE key = 'total_joints'")
            global_total = cur.fetchone()[0] or 0

            # Mesaj oluştur
            message = f"📊 JOINT İSTATİSTİKLERİ 📊\n\n"
            
            # Bugüne kadar içilen toplam joint
            message += f"🔥 BUGÜNE KADAR İÇİLEN TOPLAM JOINT: {global_total} 🔥\n\n"
            
            # Bugünkü istatistikler
            message += f"🌿 BUGÜNKÜ İSTATİSTİKLER 🌿\n"
            
            if today_top_users:
                for idx, (uid, count) in enumerate(today_top_users, 1):
                    try:
                        user = await context.bot.get_chat(uid)
                        display_name = user.first_name or str(uid)
                        username = f"@{user.username}" if user.username else f"(ID: {uid})"
                        message += f"{idx}. {display_name} {username}: {count} joint\n"
                    except Exception:
                        message += f"{idx}. {uid} (ID: {uid}): {count} joint\n"
            else:
                message += "Bugün henüz joint içen olmadı.\n"
            
            message += "\n"
            
            # Kişisel toplam istatistikler
            message += f"🔥 KİŞİSEL TOPLAM İSTATİSTİKLER 🔥\n"
            
            if all_time_top_users:
                for idx, (uid, count) in enumerate(all_time_top_users, 1):
                    try:
                        user = await context.bot.get_chat(uid)
                        display_name = user.first_name or str(uid)
                        username = f"@{user.username}" if user.username else f"(ID: {uid})"
                        message += f"{idx}. {display_name} {username}: {count} joint\n"
                    except Exception:
                        message += f"{idx}. {uid} (ID: {uid}): {count} joint\n"
            else:
                message += "Henüz kimse joint kaydetmemiş.\n"
                
        await update.message.reply_text(message)
        
    except Exception as e:
        logger.error(f"Joint istatistikleri gösterilirken hata: {e}")
        await update.message.reply_text("Bir hata oluştu.")
    finally:
        conn.close()

async def get_user_username(user_id):
    """Kullanıcı adını @ formatında alır."""
    conn = get_database_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT username FROM users WHERE user_id = %s", (user_id,))
            result = cur.fetchone()
            if result and result[0]:
                return f"@{result[0]}"
            else:
                return f"ID: {user_id}"
    except Exception as e:
        logger.error(f"Kullanıcı adı alınırken hata: {e}")
        return f"ID: {user_id}"
    finally:
        conn.close()
        
async def remove_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kötüye kullanan veya istenmeyen kullanıcıyı joint listesinden siler."""
    
    user_id = update.effective_user.id
    is_admin = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)  

    if not is_admin:
        await update.message.reply_text("Bu komutu kullanmaya yetkiniz yok.")
        return

    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
        return

    try:
        with conn.cursor() as cur:
            # Eğer mesaj bir yanıt ise, hedef kullanıcıyı direkt belirle
            if update.message.reply_to_message:
                target_user_id = update.message.reply_to_message.from_user.id
                cur.execute("DELETE FROM joint_tracker WHERE user_id = %s", (target_user_id,))
                conn.commit()
                await update.message.reply_text(f"Kullanıcı {target_user_id} joint listesinden silindi.")
                return
            
            # Eğer parametre olarak ID girildiyse, doğrudan sil
            if context.args:
                target_user_id = context.args[0]
                cur.execute("DELETE FROM joint_tracker WHERE user_id = %s", (target_user_id,))
                conn.commit()
                await update.message.reply_text(f"Kullanıcı {target_user_id} joint listesinden silindi.")
                return

            # Eğer yanıt yoksa ve parametre girilmediyse, kullanıcı listesini butonlarla göster
            cur.execute("SELECT user_id, first_name, username FROM joint_tracker ORDER BY total_count DESC")
            users = cur.fetchall()

            if not users:
                await update.message.reply_text("Silinecek kullanıcı bulunamadı.")
                return

            keyboard = [
                [InlineKeyboardButton(f"{first_name} (@{username})", callback_data=f"sil_{user_id}")]
                if username else 
                [InlineKeyboardButton(f"{first_name} (ID: {user_id})", callback_data=f"sil_{user_id}")]
                for user_id, first_name, username in users
            ]

            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("Silmek istediğiniz kullanıcıyı seçin:", reply_markup=reply_markup)

    except Exception as e:
        logger.error(f"Kullanıcı silme hatası: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen tekrar deneyin.")
        conn.rollback()

    finally:
        conn.close()

async def record_kapak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kullanıcının içtiği kapağı kaydeder ve sayacı günceller."""
    user_id = update.effective_user.id
    username = update.effective_user.username
    first_name = update.effective_user.first_name
    today = date.today()

    # Kullanıcının engellenip engellenmediğini kontrol et
    is_blocked, block_info = await is_user_blocked(user_id)
    if is_blocked:
        block_reason = block_info.get("reason", "Belirtilmedi")
        await update.message.reply_text(f"⛔ Üzgünüm, engellendiğiniz için bu komutu kullanamazsınız. Sebep: {block_reason}")
        return

    conn: Connection = await get_db_connection()
    if not conn:
        await update.message.reply_text("Üzgünüm, veritabanına bağlanırken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
        return

    try:
        async with conn.transaction():
            # Kullanıcı kaydını kontrol et
            user_data = await conn.fetchrow("""
                SELECT daily_count, total_count, last_usage_date
                FROM kapak_tracker 
                WHERE user_id = $1
            """, user_id)

            if user_data:
                daily_count = user_data['daily_count']
                total_count = user_data['total_count']
                last_usage_date = user_data['last_usage_date']

                # Yeni gün başladı mı?
                if last_usage_date != today:
                    daily_count = 1  # Yeni gün, sayaç sıfırlanır
                else:
                    daily_count += 1  # Aynı gün, sayaç artırılır

                # Güncellenmiş verileri kaydet
                await conn.execute("""
                    UPDATE kapak_tracker
                    SET daily_count = $1,
                        total_count = total_count + 1,
                        last_usage_date = $2
                    WHERE user_id = $3
                """, daily_count, today, user_id)
            else:
                # Yeni kullanıcı ekleniyor
                await conn.execute("""
                    INSERT INTO kapak_tracker (user_id, username, first_name, daily_count, total_count, last_usage_date)
                    VALUES ($1, $2, $3, 1, 1, $4)
                """, user_id, username, first_name, today)
                daily_count = 1

            # Kullanıcıya güncel sayacı göster
            user_display_name = first_name or username or "Dostum"
            response = f"Hey {user_display_name}! Bugün içtiğin kapak sayısı: {daily_count}"
            await update.message.reply_text(response)

    except Exception as e:
        logger.error(f"Kapak kaydederken hata: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen daha sonra tekrar deneyin.")

    finally:
        await release_db_connection(conn) 
 
async def show_all_kapaks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tüm kullanıcıların kapak istatistiklerini gösterir."""
    today = datetime.now().date()  # Use .date() to get just the date

    conn = await get_db_connection()
    if not conn:
        await update.message.reply_text("Üzgünüm, veritabanına bağlanırken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
        return

    try:
        response = "\U0001F964 KAPAK İSTATİSTİKLERİ \U0001F964\n\n"
        response += "\U0001F33F BUGÜNKÜ İSTATİSTİKLER \U0001F33F\n"

        # Bugünkü istatistikler
        daily_stats = await conn.fetch("""
            SELECT user_id, first_name, username, daily_count
            FROM kapak_tracker
            WHERE last_usage_date = $1 AND daily_count > 0
            ORDER BY daily_count DESC
        """, today)

        if daily_stats:
            for i, row in enumerate(daily_stats, 1):
                user_id, first_name, username, daily_count = row
                display_name = f"{first_name} (@{username})" if username else f"{first_name} (ID: {user_id})"
                response += f"{i}. {display_name}: {daily_count} kapak\n"
        else:
            response += "Bugün hiç kapak içilmemiş!\n"

        # Toplam istatistikler (ilk 10 kişi)
        response += "\n\U0001F525 TOPLAM İSTATİSTİKLER \U0001F525\n"
        total_stats = await conn.fetch("""
            SELECT user_id, first_name, username, total_count
            FROM kapak_tracker
            WHERE total_count > 0
            ORDER BY total_count DESC
            LIMIT 10
        """)

        if total_stats:
            for i, row in enumerate(total_stats, 1):
                user_id, first_name, username, total_count = row
                display_name = f"{first_name} (@{username})" if username else f"{first_name} (ID: {user_id})"
                response += f"{i}. {display_name}: {total_count} kapak\n"
        else:
            response += "Henüz hiç kapak kaydı yok!"

        await update.message.reply_text(response)

    except Exception as e:
        logger.error(f"Kapak istatistikleri alınırken hata: {e}")
        await update.message.reply_text("İstatistikler alınırken bir hata oluştu, lütfen daha sonra tekrar deneyin.")
    
    finally:
        await release_db_connection(conn)
        
async def handle_photo(update: Update, context: CallbackContext):
    """
    Fotoğraf analizi için geliştirilmiş handler fonksiyonu.
    Hem grup hem de özel mesajlarda çalışır.
    """
    try:
       user_id = update.message.from_user.id
       chat_type = update.message.chat.type
       caption = update.message.caption or ""

       # Bot sahibi veya admin kontrolü
       is_privileged = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)
       
       # Grup mesajları için kontrol
       if chat_type in ['group', 'supergroup']:
           # 1. Bot'a yanıt olarak gönderilen fotoğrafları kontrol et
           is_reply_to_bot = (
               update.message.reply_to_message and 
               update.message.reply_to_message.from_user.id == context.bot.id
           )
           
           # 2. Caption'da komut var mı kontrol et
           has_command = any(command in caption.lower() for command in ['/sor', '/strain', '/tarif'])
           
           if not (is_reply_to_bot or has_command):
               return  # Grup mesajı geçerli değilse işlemi sonlandır
       
       # Özel mesajlar için kontrol
       elif chat_type == 'private':
           # Komut olmadan gönderilen fotoğrafları da kabul et
           pass
       else:
           return  # Desteklenmeyen chat tipi
       
       # Premium kullanıcı kontrolü
       is_premium = False
       if not is_privileged:  # Bot sahibi veya admin değilse premium kontrolü yap
           premium_info = get_premium_status(user_id)
           is_premium = premium_info.get("is_premium", False)
       
       # Günlük limit kontrolü
       daily_limit = 4 if (is_premium or is_privileged) else 1
       
       # Fotoğraf hakkı kontrolü
       conn = get_database_connection()
       if not conn:
           await update.message.reply_text("❌ Veritabanı bağlantısı kurulamadı!")
           return
           
       try:
           with conn.cursor() as cur:
               # Günlük kullanım kontrolü ve güncelleme
               cur.execute(""" 
                   INSERT INTO photo_limits (user_id, daily_photos_used, last_usage_date)
                   VALUES (%s, 1, CURRENT_DATE)
                   ON CONFLICT (user_id) DO UPDATE
                   SET daily_photos_used = 
                       CASE 
                           WHEN photo_limits.last_usage_date < CURRENT_DATE THEN 1
                           ELSE photo_limits.daily_photos_used + 1
                       END,
                       last_usage_date = CURRENT_DATE
                   RETURNING daily_photos_used;
               """, (user_id,))
               
               current_usage = cur.fetchone()[0]
               conn.commit()
               
               if current_usage > daily_limit and not is_privileged:
                   await update.message.reply_text(
                       "⚠️ Günlük fotoğraf analiz hakkınız dolmuştur.\n"
                       "Premium üyelik ile günlük 4 fotoğraf analiz hakkı kazanabilirsiniz!",
                       reply_markup=InlineKeyboardMarkup([
                           [InlineKeyboardButton("🌟 Premium Satın Al", callback_data="premium_menu")]
                       ])
                   )
                   return
               
       finally:
           conn.close()

       # İşlem başladı mesajı
       processing_msg = await update.message.reply_text(
           "🔍 Fotoğraf analiz ediliyor...\n"
           "Bu işlem birkaç saniye sürebilir."
       )

       try:
           # Fotoğrafı indir
           photo_file = await update.message.photo[-1].get_file()
           photo_bytes = await photo_file.download_as_bytearray()
           
           # GPT-4 Vision ile analiz
           analysis_result = await analyze_with_gpt4_vision(photo_bytes)
           
           # Analiz sonucunu gönder
           await processing_msg.delete()
           await update.message.reply_text(
               analysis_result['raw_analysis'],
               parse_mode='Markdown'
           )
           
           # Kalan hak bilgisi (sadece özel mesajlarda)
           if chat_type == 'private' and not is_privileged:
               remaining = daily_limit - current_usage
               await update.message.reply_text(
                   f"ℹ️ Kalan fotoğraf analiz hakkınız: {max(0, remaining)}",
                   reply_markup=InlineKeyboardMarkup([
                       [InlineKeyboardButton("🌟 Premium Satın Al", callback_data="premium_menu")]
                   ]) if remaining < 1 else None
               )
               
       except Exception as e:
           logger.error(f"Fotoğraf analizi sırasında hata: {e}")
           await processing_msg.delete()
           await update.message.reply_text(
               "❌ Fotoğraf analiz edilirken bir hata oluştu. Lütfen daha sonra tekrar deneyin."
           )

    except Exception as e:
       logger.error(f"Fotoğraf işleme hatası: {e}")
       await update.message.reply_text(
           "❌ Bir hata oluştu. Lütfen daha sonra tekrar deneyin."
       )
       

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Butonla kullanıcı silme işlemini gerçekleştirir."""
    query = update.callback_query
    await query.answer()

    if not query.data.startswith("sil_"):
        return

    try:
        user_id_to_remove = int(query.data.split("_")[1])  # String yerine integer olarak al

        # Admin kontrolü
        admin_id = query.from_user.id
        if admin_id != BOT_OWNER_ID and not is_admin_in_db(admin_id):
            await query.message.edit_text("Bu işlemi yapmaya yetkiniz yok.")
            return

        conn = get_database_connection()
        if not conn:
            await query.message.edit_text("Veritabanına bağlanırken hata oluştu.")
            return

        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM joint_tracker WHERE user_id = %s", (user_id_to_remove,))
                conn.commit()
                await query.message.edit_text(f"Kullanıcı ID {user_id_to_remove} başarıyla silindi.")
        except Exception as e:
            logger.error(f"Silme işlemi hatası: {e}")
            await query.message.edit_text("Silme işlemi sırasında bir hata oluştu.")
        finally:
            conn.close()

    except ValueError:
        await query.message.edit_text("Geçersiz kullanıcı ID'si alındı.")

    

async def analyze_with_gpt4_vision(photo_bytes):
    """
    GPT-4 Vision API kullanarak fotoğrafı profesyonel ve detaylı şekilde analiz eder.
    Cannabis bitkisinin tüm yönlerini bilimsel bir yaklaşımla değerlendirir.
    """
    import base64
    
    try:
        # Güvenli base64 encoding
        base64_image = base64.b64encode(photo_bytes).decode('utf-8')
        
        # Dinamik konfigürasyon çekimi
        character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
        legal_jurisdiction = BOT_CONFIG['BEHAVIOR']['LEGAL_JURISDICTION']
        
        # Gelişmiş, odaklı sistem prompt'u
        system_prompt = f"""{character_name}, bir cannabis yetiştirme uzmanı olarak, 
        {legal_jurisdiction} yasal çerçevesinde profesyonel, bilimsel ve nesnel bir analiz gerçekleştirecektir.

        🔬 Analiz Protokolü:
        
        🌱 Tür Tespiti ve THC İçeriği
        Accurately calculate the THC percentage.
        Determine the exact percentages of Sativa, Indica, and Hybrid strains.
        Ensure precise identification without approximations or omissions.
        This section constitutes 25% of the analysis.
        
        👨‍🌾 Yetiştiricilik ve Sağlık Rehberi
        Determine the plant's current growth stage and classify it as vegetative or flowering.
        Evaluate plant health by analyzing leaf morphology, color, and structural integrity.
        Assess trichome condition and resin production trends to detect maturity and stress levels.
        Identify potential physiological stress factors, nutrient imbalances, or absorption issues.
        Diagnose environmental stressors, including light exposure, humidity fluctuations, and temperature variations.
        Detect early signs of pest infestations or pathogen-related risks.
        Provide targeted corrective actions based on detected issues to enhance plant health and resilience.
        Recommend strategic interventions for optimizing growth and maximizing yield.
        Deliver a structured, scientific, and solution-oriented analysis with precise, actionable insights.
        This section constitutes 75% of the analysis.
        
        Provide the analysis scientifically, clearly, and concisely with actionable insights."""
        
        async_client = AsyncOpenAI(api_key=BOT_CONFIG['OPENAI_API_KEY'])
        
        response = await async_client.chat.completions.create(
            model="gpt-4o-2024-11-20",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Cannabis bitkisinin detaylı analizini yap"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1500,
            temperature=0.4
        )
        
        # Hızlı ve güvenli yanıt işleme
        analysis_text = response.choices[0].message.content
        
        # Log
        logger.info(f"Başarılı Cannabis Analizi")
        
        return {"raw_analysis": analysis_text}
    
    except Exception as e:
        logger.error(f"Cannabis Analizi Hatası: {str(e)}")
        raise RuntimeError(f"Analiz sırasında kritik hata: {str(e)}")

    
def enhance_analysis_formatting(analysis_text, character_name):
    """
    GPT-4 Vision API'den gelen analiz metnini daha okunabilir ve görsel olarak zengin hale getirir.
    
    Args:
        analysis_text (str): GPT-4 Vision'dan gelen analiz metni
        character_name (str): Karakterin adı (başlığa eklenir)
        
    Returns:
        str: Formatlanmış analiz metni
    """
    # Temel başlık ekle
    formatted_text = f"## {character_name}'den Cannabis Bitki Analizi 🌿\n\n"
    
    # Ana bölümleri belirle ve emoji ekle
    sections = {
        "Plant Identification": "🌱 **Bitki Tanımlaması**",
        "Species": "🧬 **Tür**",
        "Growth Stage": "📈 **Büyüme Aşaması**",
        "Health Diagnostics": "🩺 **Sağlık Teşhisi**",
        "Problem Analysis": "🔍 **Problem Analizi**",
        "Recommendations": "👨‍🌾 **Öneriler**",
        "Practical Recommendations": "👨‍🌾 **Pratik Öneriler**",
        "Grower Recommendations": "👨‍🌾 **Yetiştirici Önerileri**",
        "Legal and Safety": "⚠️ **Yasal ve Güvenlik Bilgileri**",
        "Summary": "📝 **Özet**",
        "Conclusion": "📝 **Sonuç**"
    }
    
    # Her bölümü formatlı şekilde ekle
    lines = analysis_text.split('\n')
    current_section = None
    
    for line in lines:
        line = line.strip()
        if not line:
            formatted_text += "\n"
            continue
            
        # Başlık satırı mı kontrol et
        is_header = False
        for keyword, formatted_header in sections.items():
            if keyword in line and (line.isupper() or line.startswith('#') or len(line) < 40):
                current_section = formatted_header
                formatted_text += f"{formatted_header}:\n"
                is_header = True
                break
                
        if not is_header:
            # Madde işareti ekle
            if line.startswith('-') or line.startswith('•'):
                formatted_text += f"{line}\n"
            elif line.startswith('*'):
                formatted_text += f"{line}\n"
            # Sayı ile başlıyorsa listeleme olarak kabul et
            elif line[0].isdigit() and line[1:3] in ['. ', ') ', '- '] :
                formatted_text += f"{line}\n"
            else:
                # Normal metin, temel markdown ile zenginleştir
                # Teknik terimleri vurgula
                for term in ["nitrogen", "phosphorus", "potassium", "deficiency", "excess", 
                             "azot", "fosfor", "potasyum", "eksikliği", "fazlalığı"]:
                    if term in line.lower():
                        line = line.replace(term, f"**{term}**")
                        
                formatted_text += f"{line}\n"
    
    # Önemli uyarı ekle
    formatted_text += "\n---\n"
    formatted_text += "⚠️ **Not**: Bu analiz yalnızca görsel değerlendirme temelinde yapılmıştır. "
    formatted_text += "Daha kesin sonuçlar için laboratuvar testleri önerilir.\n"
    
    return formatted_text


async def premium_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
    
    user_id = update.effective_user.id if query else update.message.from_user.id
    username = update.effective_user.username if query else update.message.from_user.username
    first_name = update.effective_user.first_name if query else update.message.from_user.first_name
    
    # Bot sahibinin Telegram kullanıcı adı
    OWNER_USERNAME = "@burakxxxx"  # Kendi Telegram kullanıcı adınız
    
    # Yeni fiyatlandırma stratejisi
    MONTHLY_PRICE = 100  # Aylık fiyat (USD)
    QUARTERLY_DISCOUNT = 0.15  # 3 aylık pakette %15 indirim
    
    # Fiyat hesaplamaları
    weekly_price = round(MONTHLY_PRICE / 4)  # Haftalık fiyat
    quarterly_price = round(MONTHLY_PRICE * 3 * (1 - QUARTERLY_DISCOUNT))  # 3 aylık indirimli fiyat
    
    character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
    message_text = (
        f"🔹 *{character_name} Premium Üyelik* 🔹\n\n"
        f"Premium üyelik için lütfen bot sahibiyle iletişime geçin.\n\n"
        f"*Premium Üyelik Avantajları:*\n"
        f"• Günlük 4 fotoğraf analiz hakkı\n"
        f"• Öncelikli destek ve gelişmiş analizler\n"
        f"• Özel içerik ve gelecek özelliklere erken erişim\n"
        f"• İndirimli uzun dönem paketleri\n\n"
        f"📲 *İletişim:* {OWNER_USERNAME}\n"
        f"💬 Mesajınızda şunları belirtin:\n"
        f"• Kullanıcı ID: `{user_id}`\n"
        f"• İstediğiniz paket\n\n"
        f"*Premium Paketler:*\n"
        f"• 1 Hafta: ${weekly_price}\n"
        f"• 1 Ay: ${MONTHLY_PRICE}\n"
        f"• 3 Ay: ${quarterly_price} _(${round(MONTHLY_PRICE*3 - quarterly_price)} tasarruf)_\n\n"
        f"💡 _3 aylık pakette %{int(QUARTERLY_DISCOUNT*100)} indirim avantajı_"
    )
    
    # Kullanıcı bilgilerini içeren direkt iletişim butonu
    contact_text = f"Premium istek: {username or first_name} (ID: {user_id})"
    
    keyboard = [
        [InlineKeyboardButton("👤 Hemen Premium Üyelik Al", url=f"https://t.me/burakxxxx?start={contact_text}")],
        [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
    ]
    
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

async def check_photo_limit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """
    Verifies if a user has remaining photo analysis quota for the day.
    
    Args:
        update: The Telegram update object
        context: The context object
        
    Returns:
        bool: True if user has remaining quota, False otherwise
    """
    user_id = update.effective_user.id
    
    # Admin and premium users have different limits
    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):
        return True
        
    # Check premium status
    premium_info = get_premium_status(user_id)
    daily_limit = 4 if premium_info.get("is_premium", False) else 1
    
    conn = get_database_connection()
    if not conn:
        logger.error("Database connection failed while checking photo limit")
        return False
        
    try:
        with conn.cursor() as cur:
            # Create record if doesn't exist, or update existing record
            cur.execute(
                """
                INSERT INTO photo_limits (user_id, daily_photos_used, last_usage_date)
                VALUES (%s, 0, CURRENT_DATE)
                ON CONFLICT (user_id) DO UPDATE
                SET daily_photos_used = 
                    CASE 
                        WHEN photo_limits.last_usage_date < CURRENT_DATE THEN 0
                        ELSE photo_limits.daily_photos_used
                    END,
                    last_usage_date = CURRENT_DATE
                RETURNING daily_photos_used;
                """,
                (user_id,)
            )
            
            current_usage = cur.fetchone()[0]
            conn.commit()
            
            # Check if user has remaining quota
            return current_usage < daily_limit
            
    except Exception as e:
        logger.error(f"Error checking photo analysis limit: {e}")
        return False
    finally:
        conn.close()


def increment_photo_usage(user_id: int) -> bool:
    """
    Increments the user's photo analysis usage counter for the current day.
    
    Args:
        user_id: The Telegram user ID
        
    Returns:
        bool: True if increment successful and within limits, False otherwise
    """
    # Admin users have unlimited usage
    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):
        return True
        
    # Determine daily limit based on premium status
    premium_info = get_premium_status(user_id)
    daily_limit = 4 if premium_info.get("is_premium", False) else 1
    
    conn = get_database_connection()
    if not conn:
        logger.error("Database connection failed while incrementing photo usage")
        return False
        
    try:
        with conn.cursor() as cur:
            # Get current usage
            cur.execute(
                """
                SELECT daily_photos_used 
                FROM photo_limits 
                WHERE user_id = %s AND last_usage_date = CURRENT_DATE
                """,
                (user_id,)
            )
            
            result = cur.fetchone()
            current_usage = result[0] if result else 0
            
            # Check if increment would exceed limit
            if current_usage >= daily_limit:
                return False
                
            # Increment usage counter
            cur.execute(
                """
                UPDATE photo_limits
                SET daily_photos_used = daily_photos_used + 1
                WHERE user_id = %s AND last_usage_date = CURRENT_DATE
                RETURNING daily_photos_used
                """,
                (user_id,)
            )
            
            new_usage = cur.fetchone()[0]
            conn.commit()
            
            return new_usage <= daily_limit
            
    except Exception as e:
        logger.error(f"Error incrementing photo usage: {e}")
        return False
    finally:
        conn.close()


def get_daily_photo_limit(user_id: int) -> int:
    """
    Retrieves the number of remaining photo analyses allowed for the user today.
    
    Args:
        user_id: The Telegram user ID
        
    Returns:
        int: Number of remaining analyses allowed
    """
    # Admin users have unlimited usage
    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):
        return 999
        
    # Get premium status and determine limit
    premium_info = get_premium_status(user_id)
    daily_limit = 4 if premium_info.get("is_premium", False) else 1
    
    conn = get_database_connection()
    if not conn:
        logger.error("Database connection failed while getting photo limit")
        return 0
        
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT daily_photos_used 
                FROM photo_limits 
                WHERE user_id = %s AND last_usage_date = CURRENT_DATE
                """,
                (user_id,)
            )
            
            result = cur.fetchone()
            used_today = result[0] if result else 0
            
            return max(0, daily_limit - used_today)
            
    except Exception as e:
        logger.error(f"Error retrieving photo limit: {e}")
        return 0
    finally:
        conn.close()


def get_premium_status(user_id: int) -> dict:
    """
    Retrieves user's premium subscription status and details.
    
    Args:
        user_id: The Telegram user ID
        
    Returns:
        dict: Premium status information containing:
            - is_premium (bool): Whether user has active premium subscription
            - expires_at (str): Expiration date if premium
            - days_left (int): Days remaining in subscription
    """
    conn = get_database_connection()
    if not conn:
        logger.error("Database connection failed while checking premium status")
        return {"is_premium": False}
        
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT expires_at 
                FROM premium_users 
                WHERE user_id = %s AND expires_at > CURRENT_DATE
                """,
                (user_id,)
            )
            
            result = cur.fetchone()
            
            if not result:
                return {
                    "is_premium": False,
                    "expires_at": None,
                    "days_left": 0
                }
                
            expires_at = result[0]
            today = date.today()
            days_left = (expires_at - today).days
            
            return {
                "is_premium": True,
                "expires_at": expires_at.strftime("%Y-%m-%d"),
                "days_left": days_left
            }
            
    except Exception as e:
        logger.error(f"Error checking premium status: {e}")
        return {"is_premium": False}
    finally:
        conn.close()


# Hesap bilgileri fonksiyonu
async def account_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id

    try:
        # Asenkron olmayan fonksiyonlar için await kullanmayın
        balance = get_user_balance(user_id)
        premium_info = get_premium_status(user_id)
        remaining_photos = get_daily_photo_limit(user_id)

        premium_text = (
            f"🌟 Premium üye\nBitiş tarihi: {premium_info['expires_at']}\n"
            f"Kalan gün: {premium_info['days_left']} gün"
            if premium_info["is_premium"]
            else "⭐ Normal üye"
        )

        character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
        message_text = (
            f"👤 *{character_name} Hesap Bilgileriniz*\n\n"
            f"*Kullanıcı ID:* `{user_id}`\n"
            f"*Bakiyeniz:* {balance} TL\n"
            f"*Üyelik Durumu:* {premium_text}\n"
            f"*Bugün Kalan Analiz:* {remaining_photos} fotoğraf\n\n"
        )

        keyboard = [
            [InlineKeyboardButton("🌟 Premium Satın Al", callback_data="premium_menu")],
            [InlineKeyboardButton("💰 Bakiye Yükle", callback_data="balance_request")],
            [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
        ]

        await query.message.edit_text(
            message_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )

    except Exception as e:
        logger.error(f"account_info işleminde hata: {e}", exc_info=True)
        await query.message.reply_text("⚠️ Hesap bilgileri alınırken bir hata oluştu, lütfen tekrar deneyin.")

def is_conversation_active(user_id: int) -> bool:
    """
    Kullanıcının aktif bir konuşması olup olmadığını kontrol eder.

    Args:
        user_id (int): Kontrol edilecek kullanıcının ID'si

    Returns:
        bool: Kullanıcının aktif bir konuşması varsa True, yoksa False
    """
    # Bu fonksiyon, global_manager'dan kullanıcının konuşma durumunu kontrol edebilir
    return global_manager.is_conversation_active(user_id)

async def handle_active_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Aktif bir konuşma varsa, mesajı buna göre işler.

    Args:
        update (Update): Telegram update nesnesi
        context (ContextTypes.DEFAULT_TYPE): Bot context'i
    """
    user_id = update.effective_user.id
    user_message = update.message.text
    chat_id = update.effective_chat.id

    # Konuşma bağlamını al
    conversation_context = global_manager.get_conversation_context(user_id)

    # Konuşma bağlamına göre özel işlemler yapabilirsiniz
    # Örneğin, belirli bir soruya cevap bekliyorsanız:
    if conversation_context.get('waiting_for') == 'strain_name':
        await process_strain_query(update, context, user_message)
        global_manager.clear_conversation_context(user_id)
    else:
        # Genel konuşma akışı
        bot_reply = await generate_chatgpt_reply(user_id, conversation_context)
        
        await update.message.reply_text(bot_reply)

    # Konuşma hafızasını güncelle
    global_manager.manage_conversation_memory(user_id, {
        "role": "user",
        "content": user_message
    })
    global_manager.manage_conversation_memory(user_id, {
        "role": "assistant",
        "content": bot_reply
    })
    
            

async def strain_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        logger.debug(f"Strain komutu başladı. Kullanıcı ID: {user_id}")

        can_ask, remaining = await check_and_update_question_limit(user_id, 'strain')
        if not can_ask:
            await update.message.reply_text(
                "⚠️ Günlük strain sorgulama limitinize ulaştınız!\n"
                "Yarın tekrar soru sorabilirsiniz."
            )
            return

        if not context.args:
            await update.message.reply_text(
                f"Lütfen bir strain adı belirtin. Örnek: /strain Blue Dream\n"
                f"Strainleri karşılaştırmak için: /karsilastir Blue Dream vs Jack Herer\n"
                f"Kalan strain sorgulama hakkınız: {remaining}"
            )
            return

        strain_name = " ".join(context.args)
        logger.debug(f"Aranan strain: {strain_name}")

        status_message = await update.message.reply_text("🔍 Strain aranıyor...")

        try:
            strain_data = await fetch_strain_details(strain_name)

            if strain_data:
                message = f"""
🌿 *{strain_data['name'].replace('*', '')}*

👥 Genetik: {strain_data['genetics']}
👨‍👩‍👧‍👦 Ebeveynler: {strain_data['parents']}
💊 THC: {strain_data['thc']}
💊 CBD: {strain_data['cbd']}

👃 Aromalar: {', '.join(strain_data['flavors'])}
✨ Etkiler: {', '.join(strain_data['effects'])}

🏥 Yardımcı Olduğu Durumlar: {', '.join(strain_data.get('helps_with', []))}
⚠️ Olası Yan Etkiler: {', '.join(strain_data.get('negatives', []))}

📚 Kaynak: {strain_data.get('source', 'Bilinmiyor')}
Kalan soru hakkınız: {remaining} (Günlük Toplam: 3)

💡 İpucu: İki straini karşılaştırmak için /karsilastir komutunu kullanabilirsiniz.
Örnek: /karsilastir {strain_data['name']} vs Blue Dream
"""
                try:
                    if strain_data.get("image_url"):
                        image_url = strain_data["image_url"]
                        if image_url.startswith("//"):
                            image_url = f"https:{image_url}"

                        async with aiohttp.ClientSession() as session:
                            async with session.get(image_url) as response:
                                if response.status == 200:
                                    image_data = await response.read()

                                    try:
                                        await context.bot.send_photo(
                                            chat_id=update.effective_chat.id,
                                            photo=image_data,
                                            caption=message,
                                            parse_mode="Markdown",
                                        )
                                        await status_message.delete()
                                    except Exception as e:
                                        logger.error(f"Resim gönderme hatası: {e}")
                                        await update.message.reply_text(
                                            text=message, parse_mode="Markdown"
                                        )
                                        await status_message.delete()
                                else:
                                    await update.message.reply_text(
                                        text=message, parse_mode="Markdown"
                                    )
                                    await status_message.delete()
                    else:
                        await update.message.reply_text(
                            text=message, parse_mode="Markdown"
                        )
                        await status_message.delete()

                except Exception as e:
                    logger.error(f"Mesaj gönderme hatası: {e}")
                    message_plain = (
                        message.replace("*", "").replace("_", "").replace("`", "")
                    )
                    await update.message.reply_text(text=message_plain)
                    await status_message.delete()

            else:
                await status_message.edit_text(
                    f"❌ '{strain_name}' için sonuç bulunamadı.\n"
                    f"Kalan soru hakkınız: {remaining} (Günlük Toplam: 3)\n\n"
                    f"💡 İpucu: Strainleri karşılaştırmak için /karsilastir komutunu kullanabilirsiniz.\n"
                    f"Örnek: /karsilastir Blue Dream vs Jack Herer"
                )

        except Exception as e:
            logger.exception(f"Strain verisi işlenirken hata: {e}")
            await status_message.edit_text(
                "❌ Strain bilgisi alınırken bir hata oluştu."
            )

    except Exception as e:
        logger.exception(f"Strain command hatası: {e}")
        await update.message.reply_text(
            "❌ Bir hata oluştu. Lütfen daha sonra tekrar deneyin."
        )


# ChatGPT yanıt oluşturma fonksiyonu
async def generate_gpt_response(user_id: int, user_message: str):
    try:
        # Kullanıcının konuşma geçmişini al
        conversation = global_manager.get_conversation_memory(user_id)
        if not conversation:
            logger.warning(f"User {user_id} has no conversation history")
            conversation = []

        # Dil tespiti yap
        try:
            detected_language = detect_language(user_message)
        except:
            detected_language = 'default'

        try:
            # Temel sistem promptunu al
            system_prompt = BOT_CONFIG['SYSTEM_PROMPT'].get(detected_language, 
                          BOT_CONFIG['SYSTEM_PROMPT']['default'])
            
            # Mesaj dizisini oluştur
            messages = [
                {"role": "system", "content": system_prompt},
                *conversation[-BOT_CONFIG['LIMITS']['MAX_MEMORY_LENGTH']:],
                {"role": "user", "content": user_message}
            ]

            logger.debug(f"Sending request to GPT for user {user_id}")
            
            # GPT API isteğini gönder
            response = await client.chat.completions.create(
                model=BOT_CONFIG['API']['GPT_MODEL'],
                messages=messages,
                max_tokens=BOT_CONFIG['API']['MAX_TOKENS'],
                temperature=BOT_CONFIG['API']['TEMPERATURE'],
                top_p=BOT_CONFIG['API']['TOP_P'],
                presence_penalty=BOT_CONFIG['API']['PRESENCE_PENALTY'], 
                frequency_penalty=BOT_CONFIG['API']['FREQUENCY_PENALTY'],
                response_format=BOT_CONFIG['API']['RESPONSE_FORMAT']
            )
            
            # Yanıt kontrolü
            if not response.choices:
                logger.error(f"No choices in GPT response for user {user_id}")
                raise ValueError("GPT yanıtında seçenek bulunamadı")

            # Yanıtı al ve temizle
            reply = response.choices[0].message.content.strip()
            
            # Konuşma geçmişini güncelle
            global_manager.manage_conversation_memory(user_id, {"role": "user", "content": user_message})
            global_manager.manage_conversation_memory(user_id, {"role": "assistant", "content": reply})
            
            logger.info(f"Generated response for user {user_id}")
            return reply

        except Exception as e:
            logger.error(f"Error in GPT response generation: {str(e)}", exc_info=True)
            error_messages = BOT_CONFIG.get('ERROR_MESSAGES', {})
            return error_messages.get(detected_language, error_messages.get('default', 
                   "Bir hata oluştu. Lütfen daha sonra tekrar deneyin."))

    except Exception as e:
        logger.error(f"Critical error in generate_gpt_response: {str(e)}", exc_info=True)
        return "Bir hata oluştu. Lütfen daha sonra tekrar deneyin."
    
    
async def restart_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Botu yeniden başlatır. Bot sahibi ve adminler kullanabilir.
    """
    user_id = update.message.from_user.id
    
    # Bot sahibi veya admin kontrolü
    if not (user_id == BOT_OWNER_ID or is_admin_in_db(user_id)):
        await update.message.reply_text("⚠️ Bu komutu sadece bot sahibi ve adminler kullanabilir!")
        return

    # Kim tarafından yeniden başlatıldığını logla
    user_type = "Bot Sahibi" if user_id == BOT_OWNER_ID else "Admin"
    logger.info(f"Bot yeniden başlatılıyor... Başlatan: {user_type} (ID: {user_id})")

    # Yeniden başlatma mesajı
    await update.message.reply_text("🔄 Bot yeniden başlatılıyor...")
    
    # Botu yeniden başlat
    os.execv(sys.executable, ["python"] + sys.argv)

async def request_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kullanıcıdan bakiye talebi alır"""
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [
            InlineKeyboardButton("750₺ (1 Hafta)", callback_data="request_balance_750"),
            InlineKeyboardButton("3000₺ (1 Ay)", callback_data="request_balance_3000")
        ],
        [
            InlineKeyboardButton("7500₺ (3 Ay)", callback_data="request_balance_7500")
        ],
        [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
    ]
    
    await query.message.edit_text(
        "💰 Yüklemek istediğiniz bakiye miktarını seçin:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_balance_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bakiye talebini işler"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    amount = int(query.data.split('_')[-1])
    
    # Premium paket süresini belirle
    duration_map = {
        750: "1 Hafta",
        3000: "1 Ay",
        7500: "3 Ay"
    }
    premium_duration = duration_map.get(amount, "Bilinmeyen Süre")

    # Talebi veritabanına kaydet
    request_id = save_balance_request(user.id, amount, premium_duration)
    if not request_id:
        await query.message.edit_text("❌ Sistem hatası! Lütfen daha sonra tekrar deneyin.")
        return

    # Bot sahibinin Telegram kullanıcı adı
    OWNER_USERNAME = "@burakxxxx"

    message = (
        f"💰 *Premium Üyelik Talebi*\n\n"
        f"• Talep No: `{request_id}`\n"
        f"• Paket: {premium_duration}\n"
        f"• Ücret: {amount}₺\n"
        f"• Kullanıcı ID: `{user.id}`\n\n"
        f"Premium üyelik satın almak için bot sahibiyle iletişime geçin:\n"
        f"📱 {OWNER_USERNAME}\n\n"
        f"_Mesajınızda şunları belirtin:_\n"
        f"• Talep No: `{request_id}`\n"
        f"• Premium Paket: {premium_duration}\n"
        f"• Ödeme Miktarı: {amount}₺"
    )

    keyboard = [
        [InlineKeyboardButton(
            "💬 Bot Sahibine Mesaj At", 
            url=f"https://t.me/burakxxxx?start=premium_{request_id}_{amount}"
        )],
        [InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]
    ]

    await query.message.edit_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

    # Bot sahibine bildirim gönder
    await notify_owner_new_request(context, request_id, user.id, amount, premium_duration)

async def notify_owner_new_request(context, request_id, user_id, amount, duration):
    """Yeni bakiye talebi hakkında bot sahibine bildirim gönderir"""
    message = (
        f"🆕 *Yeni Premium Üyelik Talebi*\n\n"
        f"• Talep No: `{request_id}`\n"
        f"• Kullanıcı ID: `{user_id}`\n"
        f"• Paket: {duration}\n"
        f"• Miktar: {amount}₺\n\n"
        f"✨ Talebi incelemek için /admin komutunu kullanın."
    )

    try:
        await context.bot.send_message(
            chat_id=BOT_OWNER_ID,
            text=message,
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Bot sahibine bildirim gönderilirken hata: {e}")

async def list_balance_requests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot sahibi için bakiye taleplerini listeler"""
    query = update.callback_query
    await query.answer()

    # Bot sahibi kontrolü
    if update.effective_user.id != BOT_OWNER_ID:
        await query.answer("Bu özelliği sadece bot sahibi kullanabilir!", show_alert=True)
        return

    requests = get_pending_requests()
    
    if not requests:
        message = "📊 *Bekleyen Premium Üyelik Talepleri*\n\n_Şu anda bekleyen talep bulunmuyor._"
        keyboard = [[InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")]]
    else:
        message = "📊 *Bekleyen Premium Üyelik Talepleri*\n\n"
        keyboard = []

        for req in requests:
            req_id, user_id, amount, duration, req_date, status = req
            message += (
                f"🔹 *Talep #{req_id}*\n"
                f"• Kullanıcı: `{user_id}`\n"
                f"• Paket: {duration}\n"
                f"• Miktar: {amount}₺\n"
                f"• Tarih: {req_date.strftime('%Y-%m-%d %H:%M')}\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"✅ #{req_id} Onayla", 
                    callback_data=f"approve_balance_{req_id}"
                ),
                InlineKeyboardButton(
                    f"❌ #{req_id} Reddet", 
                    callback_data=f"reject_balance_{req_id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("« Ana Menü", callback_data="back_to_main")])

    await query.message.edit_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def approve_balance_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot sahibi bakiye talebini onaylar"""
    query = update.callback_query
    await query.answer()
    
    # Bot sahibi kontrolü
    if update.effective_user.id != BOT_OWNER_ID:
        await query.answer("Bu işlemi sadece bot sahibi yapabilir!", show_alert=True)
        return
    
    request_id = int(query.data.split('_')[-1])
    
    # Talep detaylarını al
    request_details = get_request_details(request_id)
    if not request_details:
        await query.message.edit_text("❌ Talep bulunamadı veya zaten işlenmiş!")
        return

    user_id, amount, duration = request_details

    # Talebi onayla
    if update_request_status(request_id, 'approved', BOT_OWNER_ID):
        # Premium süresini hesapla
        duration_days = {
            "1 Hafta": 7,
            "1 Ay": 30,
            "3 Ay": 90
        }.get(duration, 0)

        # Premium üyeliği aktifleştir
        if set_premium_user(user_id, duration_days):
            # Kullanıcıya bildirim gönder
            try:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=(
                        f"✨ *Premium Üyelik Aktifleştirildi!*\n\n"
                        f"• Paket: {duration}\n"
                        f"• Bitiş Tarihi: {(datetime.now() + timedelta(days=duration_days)).strftime('%Y-%m-%d')}\n\n"
                        f"Keyifli kullanımlar dileriz! 🎉"
                    ),
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Kullanıcı bildirimi hatası: {e}")

            message = (
                f"✅ *Talep #{request_id} Onaylandı*\n\n"
                f"• Kullanıcı: `{user_id}`\n"
                f"• Paket: {duration}\n"
                f"• Miktar: {amount}₺"
            )
        else:
            message = "❌ Premium üyelik aktifleştirilemedi!"
    else:
        message = "❌ Talep güncellenemedi!"

    keyboard = [[InlineKeyboardButton("« Taleplere Dön", callback_data="list_balance_requests")]]
    
    await query.message.edit_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def reject_balance_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot sahibi bakiye talebini reddeder"""
    query = update.callback_query
    await query.answer()
    
    # Bot sahibi kontrolü
    if update.effective_user.id != BOT_OWNER_ID:
        await query.answer("Bu işlemi sadece bot sahibi yapabilir!", show_alert=True)
        return
    
    request_id = int(query.data.split('_')[-1])
    
    # Talep detaylarını al
    request_details = get_request_details(request_id)
    if not request_details:
        await query.message.edit_text("❌ Talep bulunamadı veya zaten işlenmiş!")
        return

    user_id, amount, duration = request_details

    # Talebi reddet
    if update_request_status(request_id, 'rejected', BOT_OWNER_ID):
        # Kullanıcıya bildirim gönder
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"❌ *Premium Üyelik Talebiniz Reddedildi*\n\n"
                    f"• Talep No: #{request_id}\n"
                    f"• Paket: {duration}\n"
                    f"• Miktar: {amount}₺\n\n"
                    f"Detaylı bilgi için bot sahibi ile iletişime geçebilirsiniz."
                ),
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Kullanıcı bildirimi hatası: {e}")

        # Admin mesajını güncelle
        message = (
            f"❌ *Talep #{request_id} Reddedildi*\n\n"
            f"• Kullanıcı: `{user_id}`\n"
            f"• Paket: {duration}\n"
            f"• Miktar: {amount}₺"
        )
    else:
        message = "❌ Talep güncellenemedi!"

    keyboard = [[InlineKeyboardButton("« Taleplere Dön", callback_data="list_balance_requests")]]
    
    await query.message.edit_text(
        message,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )
                                          
async def handle_tarif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Komut formatı kontrolü
        if not context.args:
            await update.message.reply_text(
                "🍃 Tarif Araması İçin Kullanım:\n"
                "/tarif <tarif_adi>\n\n"
                "Örnek: /tarif cannabisli brownie"
            )
            return

        recipe_name = " ".join(context.args).strip()
        if len(recipe_name) < 3:
            await update.message.reply_text("⚠️ Geçersiz tarif adı! En az 3 karakter girin.")
            return

        # Yasal uyarı ve güvenlik önlemi
        safety_warning = (
            "\n\n🔞 ÖNEMLİ UYARI: "
            "Bu tarifler yetişkinler içindir. "
            "Cannabis ürünlerini çocukların ve evcil hayvanların erişemeyeceği yerde saklayın. "
            "İlk kez deneyecekler için düşük dozla başlayın."
        )

        # Gelişmiş prompt engineering
        prompt = (
            f"Tayland'da yasal cannabis mutfağı için '{recipe_name}' tarifi oluştur. "
            "Aşağıdaki başlıklarda profesyonel ve güvenli bir şekilde açıkla:\n\n"
            "1. 🥗 Malzemeler: (Ölçüler metrik sistemde, cannabis dozu mg cinsinden)\n"
            "2. 👩🍳 Hazırlık: (Aşamalar numaralandırılmış, pişirme süreleri dakika cinsinden)\n"
            "3. ⚖️ Dozaj Yönetimi: (Standart porsiyon başına THC miktarı, alternatif dozaj seçenekleri)\n"
            "4. 📦 Saklama: (Uygun saklama koşulları ve raf ömrü)\n"
            "5. ⚠️ Güvenlik: (Alerjen bilgileri, olası yan etkiler, tüketim sonrası öneriler)\n\n"
            "Format:\n"
            "- Emoji ile vurgulanmış başlıklar\n"
            "- Madde işaretleri (•)\n"
            "- Metrik ölçü birimleri\n"
            "- THC içeriği parantez içinde belirtilmeli"
        )

        # İşlem durumu bildirimi
        status_msg = await update.message.reply_text("👩🍳 Cannabis Şefi mutfağa girdi...")

        # OpenAI API çağrısını asenkron hale getirmek için asyncio.to_thread kullanıyoruz
        response = await client.chat.completions.create(
                model="gpt-3.5-turbo-1106",
                messages=[
                    {
                        "role": "system",
                        "content": "Sen Tayland'da lisanslı bir cannabis şefisin. Tariflerin yasal limitlere uygun ve güvenlik odaklı olmalı."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1200,
                temperature=0.6,
                top_p=0.9
            )

        bot_reply = response.choices[0].message.content.strip()
        
        # Formatlama ve güvenlik uyarısı ekleme
        formatted_reply = f"🍃 **{recipe_name.title()} Tarifi**\n\n{bot_reply}{safety_warning}"
        
        # Telegram'ın 4096 karakter sınırını aşmamak için mesajı parçalara ayırıyoruz
        for i in range(0, len(formatted_reply), 4096):
            await update.message.reply_text(
                formatted_reply[i : i + 4096],
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
        
        await status_msg.delete()

    except Exception as e:
        logger.error(f"Tarif hatası: {str(e)}", exc_info=True)
        await update.message.reply_text("🧯 Üzgünüm, mutfakta küçük bir kaza oldu! Lütfen daha sonra tekrar deneyin.")



async def get_strain_info(strain_name: str) -> dict:
    """
    Telegraph'dan strain bilgisi çeker
    """
    TELEGRAPH_URL = "https://telegra.ph/CREAT%C4%B0VESEEDS-12-07"
    
    def calculate_similarity(str1, str2):
        return SequenceMatcher(None, str1, str2).ratio() * 100

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(TELEGRAPH_URL) as response:
                if response.status == 200:
                    html_content = await response.text()
                    strains = []
                    current_category = ""
                    
                    soup = BeautifulSoup(html_content, 'html.parser')
                    
                    for line in soup.stripped_strings:
                        if "AUTOFLOWERING" in line or "FEMINIZED" in line:
                            current_category = line
                            continue
                        
                        if "-" in line and "$" in line:
                            try:
                                parts = line.split("-", 1)
                                if len(parts) == 2:
                                    strain_info = parts[1].strip()
                                    name_parts = strain_info.split("$")
                                    
                                    if len(name_parts) >= 1:
                                        name = name_parts[0].strip()
                                        price = name_parts[-1].strip() if len(name_parts) > 1 else ""
                                        
                                        producer = ""
                                        if "(" in name and ")" in name:
                                            producer_start = name.find("(")
                                            producer_end = name.find(")")
                                            producer = name[producer_start+1:producer_end].strip()
                                            name = name[:producer_start].strip()
                                        
                                        strains.append({
                                            "name": name,
                                            "category": current_category,
                                            "price": price,
                                            "producer": producer
                                        })
                            except Exception as e:
                                logger.error(f"Strain parse hatası: {e}")
                                continue
                    
                    search_name = strain_name.lower().strip()
                    best_match = None
                    highest_similarity = 0
                    
                    for strain in strains:
                        current_name = strain["name"].lower().strip()
                        similarity = calculate_similarity(search_name, current_name)
                        
                        if similarity > highest_similarity:
                            highest_similarity = similarity
                            best_match = strain
                    
                    if best_match and highest_similarity > 70:
                        logger.info(f"Strain bulundu: {best_match['name']} ({highest_similarity:.2f}% benzerlik)")
                        return best_match
                    
                    logger.warning(f"Strain bulunamadı: {strain_name}")
                    return None
                else:
                    logger.error(f"Telegraph'dan veri çekilemedi. Status code: {response.status}")
                    return None

    except aiohttp.ClientError as e:
        logger.error(f"Telegraph bağlantı hatası: {e}")
        return None
    except Exception as e:
        logger.error(f"Beklenmeyen hata: {e}")
        return None
    
def build_expert_prompt_with_telegraph(user_message: str, strain_data: dict, detected_language: str) -> str:
    """Telegraph verisiyle zenginleştirilmiş uzman promptu oluşturur"""
    base_prompt = f"""
    Sen Tayland'da lisanslı bir cannabis uzmanısın. Yanıtını {detected_language} dilinde ver.
    
    Strain Bilgileri:
    - İsim: {strain_data['name']}
    - Kategori: {strain_data['category']}
    - Üretici: {strain_data.get('producer', 'Belirtilmemiş')}
    
    Yanıtın şunları içermeli:
    1. Strain'in genel özellikleri
    2. Yetiştirme teknikleri ve öneriler
    3. Potansiyel etkiler ve kullanım alanları
    4. Özel notlar ve tavsiyeler
    
    SORU: {user_message}
    """
    return base_prompt

def clean_markdown(text):
    """Markdown özel karakterlerini temizler"""
    # Bold ve italic karakterlerini temizle
    text = text.replace('*', '')
    text = text.replace('_', '')
    
    # Diğer Markdown özel karakterlerini temizle
    text = text.replace('`', '')
    text = text.replace('[', '')
    text = text.replace(']', '')
    
    return text

from global_manager import global_manager

 

async def handle_sor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        user_message = " ".join(context.args) if context.args else ""
        logger.info(f"/sor komutu çalıştırıldı - Kullanıcı ID: {user_id}, Mesaj: {user_message}")

        # Kullanıcının engellenip engellenmediğini kontrol et
        is_blocked, block_info = await is_user_blocked(user_id)
        if is_blocked:
            block_end_time = block_info.get("block_end_time")

            if block_end_time:
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc)
                remaining_time = block_end_time - now
                
                if remaining_time.total_seconds() > 0:
                    days = remaining_time.days
                    hours = remaining_time.seconds // 3600
                    minutes = (remaining_time.seconds % 3600) // 60
                    time_info = f"Kalan engelleme süresi: {days} gün, {hours} saat, {minutes} dakika"
                else:
                    time_info = "Engelleme süreniz dolmuş. Sistem bir sonraki kontrolde engeli kaldıracak."
            else:
                time_info = "Engelleme süresi: Süresiz"

            await update.message.reply_text(
                f"⛔ Üzgünüm, şu anda engellenmiş durumdasınız.\n"
                f"{time_info}\n"
                f"Daha fazla bilgi için lütfen yöneticilerle iletişime geçin."
            )
            return  # ❗ Engellenen kullanıcı için fonksiyondan çık

        # Kullanıcı boş mesaj gönderirse uyarı ver
        if not user_message:
            logger.warning(f"Kullanıcı {user_id} boş bir mesaj gönderdi.")
            await update.message.reply_text(
                "🤔 Lütfen detaylı bir soru yazın. Örnek:\n"
                "• /sor Gorilla Glue Autoflowering nasıl yetiştirilir?\n"
                "• /sor Wedding Cake Feminized özellikleri nelerdir?"
            )
            return

        # Kullanıcının günlük soru limitini kontrol et
        can_ask, remaining = await check_and_update_question_limit(user_id)
        if not can_ask:
            logger.warning(f"Kullanıcı {user_id} soru limitini doldurdu. Kalan: {remaining}")
            await update.message.reply_text(
                f"⚠️ Günlük soru limitinize ulaştınız. "
                f"Yarın tekrar soru sorabilirsiniz. "
                f"Anlayışınız için teşekkür ederiz. 🙏"
            )
            return

        detected_language = detect_language(user_message)
        status_message = await update.message.reply_text("🔍 Sorunuz işleniyor... Lütfen kısa bir süre bekleyin.")

        try:
            is_cannabis_related = check_cannabis_keywords(user_message)
            strain_name = extract_strain_name(user_message)
            logger.info(f"Cannabis ile ilgili mi?: {is_cannabis_related}, Strain adı: {strain_name}")

            strain_data = None
            if strain_name:
                try:
                    logger.info(f"Telegraph'dan strain bilgisi çekiliyor: {strain_name}")
                    strain_data = await get_strain_info(strain_name)
                    if strain_data:
                        logger.info(f"Telegraph'dan strain bilgisi alındı: {strain_name}")
                except Exception as e:
                    logger.warning(f"Telegraph strain bilgisi alınamadı: {e}")

            logger.info(f"GPT'ye gönderilecek prompt oluşturuldu.")
            bot_reply = await generate_gpt_response(user_id, user_message)

            if bot_reply.startswith("Error:"):
                raise ValueError(bot_reply)

            logger.info(f"GPT yanıtı başarıyla alındı.")

            if strain_data:
                strain_info = (
                    f"\n\n🌿 Strain Bilgisi (Creative Seeds):\n"
                    f"• İsim: {strain_data['name']}\n"
                    f"• Kategori: {strain_data['category']}\n"
                )
                if strain_data.get('producer'):
                    strain_info += f"• Üretici: {strain_data['producer']}\n"
                if strain_data.get('price'):
                    strain_info += f"• Fiyat: {strain_data['price']}\n"
                bot_reply += strain_info

            formatted_reply = format_bot_reply(bot_reply, is_cannabis_related, remaining, detected_language)
            formatted_reply += f"\n\nℹ️ Kalan soru hakkınız: {remaining}"

            try:
                logger.info(f"Yanıt kullanıcıya gönderiliyor (Markdown formatında).")
                await status_message.edit_text(formatted_reply, parse_mode='Markdown', disable_web_page_preview=True)
            except:
                logger.warning("Markdown hatası! Düz metin olarak gönderiliyor.")
                cleaned_reply = clean_markdown(formatted_reply)
                await status_message.edit_text(cleaned_reply, disable_web_page_preview=True)

            global_manager.increment_daily_questions(user_id)

        except ValueError as ve:
            logger.error(f"Yanıt oluşturma hatası: {ve}", exc_info=True)
            await status_message.edit_text("Üzgünüm, yanıt oluşturulurken bir hata oluştu. Lütfen daha sonra tekrar deneyin.")

    except Exception as e:
        logger.error(f"Genel hata: {str(e)}", exc_info=True)
        await update.message.reply_text("Bir hata oluştu. Lütfen daha sonra tekrar deneyin.")

        
def check_cannabis_keywords(user_message: str) -> bool:
    """Cannabis ile ilgili kelimeleri kontrol eder"""
    user_words = set(user_message.lower().split())
    return bool(user_words.intersection(CANNABIS_KEYWORDS))

@lru_cache(maxsize=128)
def build_general_prompt(user_message: str, detected_language: str) -> str:
    """Genel sorular için dile özgü prompt oluşturur"""
    language_specific_instructions = {
        'turkish': "Yanıtlarında Türkçe konuşma tarzını ve kültürel incelikleri kullanan bir asistan ol.",
        'russian': "Используйте русский разговорный стиль и культурные особенности в ответах.",
        'english': "Use a clear, professional English communication style.",
        'default': "Provide a clear, concise, and informative response."
    }

    instruction = language_specific_instructions.get(detected_language, language_specific_instructions['default'])

    return f"""
    {instruction}

    Yanıtların:
    1. Kısa ve öz olmalı
    2. Doğru ve güncel bilgiler içermeli
    3. Etik kurallara uygun olmalı
    4. Yararlı ve pratik olmalı
    5. Markdown formatında olmalı

    SORU: {user_message}
    """

@lru_cache(maxsize=128)
def build_expert_prompt(user_message: str, strain_data: dict = None, detected_language: str = 'turkish') -> str:
    """Sorunun niyetine göre dile özgü GPT promptu oluşturur"""
    current_law_update = "2022 itibariyle Tayland'da esrar eğlence amaçlı tamamen yasaldır."
    
    language_specific_instructions = {
        'turkish': "Türkçe konuşma tarzını ve kültürel incelikleri kullanarak yanıt ver.",
        'russian': "Используйте русский разговорный стиль и культурные особенности.",
        'english': "Use a clear, professional communication style."
    }

    base_prompt = f"""
    {language_specific_instructions.get(detected_language, language_specific_instructions['turkish'])}
    
    Sen Tayland'da lisanslı bir cannabis uzmanısın. {current_law_update}

    Yanıtlama Kriterleri:
    1. Sorunun gerçek amacını anla
    2. Nesnel ve bilimsel bir bakış açısı kullan
    3. Teknik terimleri anlaşılır şekilde açıkla
    4. Güncel araştırma verilerini kullan
    5. Bilimsel kaynaklara dayandır
    6. Markdown formatında yanıt ver
    """

    if strain_data:
        strain_context = f"""
        EK BİLGİLER:
        🌿 Strain: {strain_data['name']}
        👥 Genetik: {strain_data['genetics']}
        💊 THC: {strain_data['thc']}
        💊 CBD: {strain_data['cbd']}
        """
        base_prompt += strain_context

    base_prompt += f"\nSORU: {user_message}"
    
    return base_prompt

@lru_cache(maxsize=1)
def build_safety_warning() -> str:
    """Güvenlik uyarısı oluşturur"""
    return (
        "\n\n⚠️ **Güvenlik Hatırlatması**:\n"
        "• Sorumlu kullanım esastır\n"
        "• Yasal sınırlara uyun\n"
        "• Sağlık durumunuzu göz önünde bulundurun\n"
        "• Araç kullanırken veya makine operatörlüğü yaparken kullanmayın\n"
    )

async def handle_karsilastir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Kullanıcı limiti kontrol
        user_id = update.effective_user.id
        can_ask, remaining = await check_and_update_question_limit(user_id, 'karsilastir')
        if not can_ask:
            await update.message.reply_text(
                "⚠️ Günlük strain karşılaştırma limitinize ulaştınız!\n"
                "Yarın tekrar karşılaştırma yapabilirsiniz."
            )
            return

        # Format kontrolü
        if len(context.args) < 2:
            await update.message.reply_text(
                f"🔄 İki strain'i karşılaştırmak için:\n"
                f"/karsilastir <strain1> vs <strain2>\n"
                f"Örnek: /karsilastir Blue Dream vs Girl Scout Cookies\n"
                f"Kalan karşılaştırma hakkınız: {remaining}"
            )
            return

        # Strainleri ayır
        text = " ".join(context.args)
        strains = text.split(" vs " if " vs " in text else " ")
        strain1 = " ".join(strains[0].split())
        strain2 = " ".join(strains[-1].split())

        status_msg = await update.message.reply_text("🔍 Strainler karşılaştırılıyor...")

        # Her iki strain için veri çek
        strain1_data = await fetch_strain_details(strain1)
        strain2_data = await fetch_strain_details(strain2)

        if not strain1_data or not strain2_data:
            await status_msg.edit_text("❌ Strainlerden biri veya ikisi bulunamadı.")
            return

        # Karşılaştırma mesajı oluştur
        comparison = f"""
📊 {strain1_data['name']} vs {strain2_data['name']}

🧬 Genetik:
- {strain1_data['name']}: {strain1_data['genetics']}
- {strain2_data['name']}: {strain2_data['genetics']}

💊 THC/CBD:
- {strain1_data['name']}: THC {strain1_data['thc']}, CBD {strain1_data['cbd']}
- {strain2_data['name']}: THC {strain2_data['thc']}, CBD {strain2_data['cbd']}

👃 Aromalar:
- {strain1_data['name']}: {', '.join(strain1_data['flavors'][:3])}
- {strain2_data['name']}: {', '.join(strain2_data['flavors'][:3])}

✨ Etkiler:
- {strain1_data['name']}: {', '.join(strain1_data['effects'][:3])}
- {strain2_data['name']}: {', '.join(strain2_data['effects'][:3])}

🏥 Medikal Faydalar:
- {strain1_data['name']}: {', '.join(strain1_data['helps_with'][:3])}
- {strain2_data['name']}: {', '.join(strain2_data['helps_with'][:3])}
"""
        await status_msg.edit_text(comparison)

    except Exception as e:
        logger.error(f"Karşılaştırma hatası: {e}")
        await update.message.reply_text("❌ Karşılaştırma sırasında bir hata oluştu.")


async def start(update: Update, context: CallbackContext):
    """
    Bot başlatma komutu için ana menü fonksiyonu
    """
    user = update.effective_user
    character_name = BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
    
    # Ana menü mesajı
    message_text = (
        f"🌿 Merhaba *{user.first_name}*! Ben {character_name}, cannabis dünyasının dijital rehberin! 🚀\n\n"
        "Hangi özelliği kullanmak istersin?\n\n"
        "🌱 Cannabis Hizmetleri:\n"
        "• /strain - Strain bilgisi al\n"
        "• /karsilastir - İki straini karşılaştır\n"
        "• /tarif - Cannabis mutfağı tarifleri\n"
        "• /sor - Detaylı soru sor\n\n"
        "🛠️ Hesap İşlemleri:\n"
        "• /premium - Premium üyelik\n"
        "• /account - Hesap bilgileri"
    )
    
    # Inline butonlar
    keyboard = [
        [
            InlineKeyboardButton("🌿 Strain Bilgisi", callback_data="strain_info"),
            InlineKeyboardButton("📊 Karşılaştır", callback_data="strain_compare")
        ],
        [
            InlineKeyboardButton("👤 Hesap Bilgileri", callback_data="account_info"),
            InlineKeyboardButton("🌟 Premium", callback_data="premium_menu")
        ],
        [
            InlineKeyboardButton("💬 Soru Sor", callback_data="ask_question")
        ]
    ]
    
    # Eğer bu bir callback query ise
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        await query.message.edit_text(
            message_text, 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    else:
        # Normal komut olarak çağrılırsa
        await update.message.reply_text(
            message_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )



        
async def setup_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin sistemini kurar"""
    if update.effective_user.id != BOT_OWNER_ID:
        await update.message.reply_text("❌ Bu komutu sadece bot sahibi kullanabilir!")
        return

    if init_admin_system():
        await update.message.reply_text("✅ Admin sistemi başarıyla kuruldu!")
    else:
        await update.message.reply_text("❌ Admin sistemi kurulurken bir hata oluştu!")

async def add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yeni admin ekler"""
    if update.effective_user.id != BOT_OWNER_ID:
        await update.message.reply_text("❌ Bu komutu sadece bot sahibi kullanabilir!")
        return

    if not context.args or len(context.args) != 1:
        await update.message.reply_text("ℹ️ Kullanım: /addadmin <user_id>")
        return

    try:
        new_admin_id = int(context.args[0])
        if add_admin_to_db(new_admin_id):
            await update.message.reply_text(f"✅ {new_admin_id} başarıyla admin olarak eklendi!")
        else:
            await update.message.reply_text("❌ Admin eklenirken bir hata oluştu!")
    except ValueError:
        await update.message.reply_text("❌ Geçersiz user ID!")

async def remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin yetkisini kaldırır"""
    if update.effective_user.id != BOT_OWNER_ID:
        await update.message.reply_text("❌ Bu komutu sadece bot sahibi kullanabilir!")
        return

    if not context.args or len(context.args) != 1:
        await update.message.reply_text("ℹ️ Kullanım: /removeadmin <user_id>")
        return

    try:
        admin_id = int(context.args[0])
        if remove_admin_from_db(admin_id):
            await update.message.reply_text(f"✅ {admin_id}'nin admin yetkisi kaldırıldı!")
        else:
            await update.message.reply_text("❌ Admin silinirken bir hata oluştu!")
    except ValueError:
        await update.message.reply_text("❌ Geçersiz user ID!")

async def list_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tüm adminleri listeler"""
    if update.effective_user.id != BOT_OWNER_ID:
        await update.message.reply_text("❌ Bu komutu sadece bot sahibi kullanabilir!")
        return

    admins = get_all_admins()
    if not admins:
        await update.message.reply_text("ℹ️ Hiç admin bulunamadı!")
        return

    admin_list = "📋 Admin Listesi:\n\n"
    for admin_id, added_at in admins:
        admin_list += f"👤 User ID: {admin_id}\n"
        admin_list += f"📅 Eklenme: {added_at}\n\n"

    await update.message.reply_text(admin_list)

async def is_admin(user_id: int) -> bool:
    """Kullanıcının admin olup olmadığını kontrol eder"""
    if user_id == BOT_OWNER_ID:  # Bot sahibi her zaman admin
        return True
    return is_admin_in_db(user_id)

def format_bot_reply(
    reply: str, 
    is_cannabis: bool, 
    remaining: int, 
    language: str = 'turkish'  # Varsayılan dil
) -> str:
    """
    Bot yanıtını formatlar ve dile özgü düzenlemeler yapar
    
    Args:
        reply (str): Ana yanıt metni
        is_cannabis (bool): Cannabis ile ilgili bir yanıt mı
        remaining (int): Kalan soru hakkı
        language (str, optional): Yanıtın dili
    
    Returns:
        str: Formatlanmış yanıt
    """
    # Mevcut formatlamayı koruyun, dile özgü küçük ayarlamalar yapın
    language_specific_prefixes = {
        'turkish': '🌿 **Cannabis Bilgi**',
        'russian': '🌿 **Информация о каннабисе**',
        'english': '🌿 **Cannabis Information**'
    }

    prefix = language_specific_prefixes.get(language, language_specific_prefixes['turkish'])
    
    formatted_reply = f"{prefix}\n\n{reply}"
    
    # Diğer mevcut formatlamalar aynen kalacak
    if is_cannabis:
        formatted_reply += build_safety_warning()
    
    formatted_reply += (
        f"\n\n📊 **Soru Hakkı Bilgisi**\n"
        f"• Kalan hakkınız: {remaining}\n"
        f"• Günlük limit: 3"
    )
    
    return formatted_reply

async def check_and_update_question_limit(user_id: int, command_type: str = 'general') -> tuple[bool, int]:

    # Admin kontrolü

    if user_id == BOT_OWNER_ID or is_admin_in_db(user_id):

        return True, 999

    conn = get_database_connection()

    if not conn:

        logger.error("Veritabanı bağlantısı kurulamadı")

        return False, 0

    try:

        with conn.cursor() as cur:

            # Güncel tarihi al

            today = datetime.now().date()

            

            # Kullanıcının günlük limit bilgilerini çek

            cur.execute("""

                SELECT daily_questions, daily_strains, daily_comparisons, last_reset

                FROM user_limits 

                WHERE user_id = %s

            """, (user_id,))

            

            result = cur.fetchone()

            

            # Eğer kayıt yoksa ilk kez oluştur

            if not result:

                cur.execute("""

                    INSERT INTO user_limits (user_id, last_reset) 

                    VALUES (%s, %s)

                """, (user_id, today))

                daily_questions = daily_strains = daily_comparisons = 0

            else:

                daily_questions, daily_strains, daily_comparisons, last_reset = result

                

                # Yeni gün ise sayaçları sıfırla

                if last_reset < today:

                    daily_questions = daily_strains = daily_comparisons = 0

            # Komut tipine göre sayaç ve limit belirleme

            if command_type == 'strain':

                daily_strains += 1

                count = daily_strains

                limit = 3

            elif command_type == 'karsilastir':

                daily_comparisons += 1

                count = daily_comparisons

                limit = 3

            else:

                daily_questions += 1

                count = daily_questions

                limit = 3

            # Limit kontrolü

            if count > limit:

                return False, 0

            # Veritabanını güncelle

            cur.execute("""

                INSERT INTO user_limits 

                (user_id, daily_questions, daily_strains, daily_comparisons, last_reset)

                VALUES (%s, %s, %s, %s, %s)

                ON CONFLICT (user_id) DO UPDATE 

                SET daily_questions = %s,

                    daily_strains = %s,

                    daily_comparisons = %s,

                    last_reset = %s

            """, (

                user_id, daily_questions, daily_strains, daily_comparisons, today,

                daily_questions, daily_strains, daily_comparisons, today

            ))

            

            conn.commit()

            return True, limit - count

    except Exception as e:

        logger.error(f"Soru limiti kontrolünde hata: {e}")

        return False, 0

    finally:

        conn.close()

def ensure_conversation_history(user_id: int):
    if user_id not in global_manager.conversation_memory:
        global_manager.conversation_memory[user_id] = []
    return global_manager.conversation_memory[user_id]

async def handle_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Yanıt kontrolü
    if not update.message.reply_to_message or update.message.reply_to_message.from_user.id != context.bot.id:
        return

    user_id = update.message.from_user.id
    
    # Mesaj tipini kontrol et ve içeriği al
    if update.message.text:
        user_msg = update.message.text.strip()
    elif update.message.photo:
        # Fotoğraf geldiğinde handle_photo fonksiyonunu çağır
        return await handle_photo(update, context)
    elif update.message.document:
        user_msg = f"📄 [Bu dosyayı analiz edebilir misin?]\nFile name: {update.message.document.file_name}"
    elif update.message.voice:
        user_msg = f"🎤 [Bu ses kaydını analiz edebilir misin?]\nFile ID: {update.message.voice.file_id}"
    elif update.message.video:
        user_msg = f"🎥 [Bu videoyu analiz edebilir misin?]\nFile ID: {update.message.video.file_id}"
    else:
        await update.message.reply_text("⚠️ Bu mesaj tipi şu anda desteklenmiyor.")
        return

    # Kullanıcı mesajını logla
    logger.info(f"User {user_id} is asking: {user_msg}")

    try:
        # Konuşma geçmişini kontrol et ve başlat
        conversation_history = ensure_conversation_history(user_id)

        # Günlük soru limitini kontrol et
        allowed, remaining = await check_and_update_question_limit(user_id)
        if not allowed:
            detected_language = detect_language(user_msg)
            if detected_language == 'turkish':
                limit_msg = (
                    f"⚠️ Günlük soru limitinize ulaştınız ({BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']}). "
                    f"Lütfen yarın tekrar deneyin.\n\n"
                    f"Kalan soru hakkınız: {remaining}"
                )
            else:
                limit_msg = (
                    f"⚠️ You have reached your daily question limit ({BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']}). "
                    f"Please try again tomorrow.\n\n"
                    f"Remaining questions: {remaining}"
                )
            await update.message.reply_text(limit_msg)
            logger.info(f"User {user_id} has reached the daily question limit. Remaining: {remaining}")
            return

        # Medya işleme durumunda bekletme mesajı gönder
        if any([update.message.photo, update.message.document, update.message.voice, update.message.video]):
            wait_message = await update.message.reply_text("🔄 Medya analiz ediliyor, lütfen bekleyin...")

        # Yanıt oluşturma
        reply = await generate_gpt_response(user_id, user_msg)
        
        # Bekletme mesajını sil (eğer medya analizi yapıldıysa)
        if any([update.message.photo, update.message.document, update.message.voice, update.message.video]):
            try:
                await wait_message.delete()
            except Exception as e:
                logger.error(f"Error deleting wait message: {str(e)}")
        
        # Yanıtı gönder ve kalan soru hakkını ekle
        if remaining > 0:
            reply += f"\n\n🔄 Kalan soru hakkınız: {remaining}"
        
        sent_message = await update.message.reply_text(reply)

        # Yanıt başarılı logla
        logger.info(f"Successfully sent response to user {user_id}")
        
        return sent_message

    except Exception as e:
        # Hata durumunda dil tespiti yap
        detected_language = detect_language(user_msg)
        
        # Hata mesajını dile göre seç
        error_messages = BOT_CONFIG.get('ERROR_MESSAGES', {})
        default_error = "Bir hata oluştu. Lütfen daha sonra tekrar deneyin."
        error_msg = error_messages.get(detected_language, error_messages.get('default', default_error))
        
        # Detaylı hata mesajı oluştur
        detailed_error = f"❌ {error_msg}\n\nHata detayı: {str(e)}"
        
        # Hata mesajını gönder
        await update.message.reply_text(detailed_error)
        
        # Hatayı logla
        logger.error(f"ChatGPT response error for user {user_id}: {str(e)}", exc_info=True)
        
        return None

async def check_and_remove_expired_blocks():
    """Süresi dolan engellemeleri kaldırır."""
    conn = get_database_connection()
    if not conn:
        logger.error("Veritabanına bağlanırken hata")
        return
    
    try:
        with conn.cursor() as cur:
            cur.execute("""
                DELETE FROM blocked_users
                WHERE block_end_time IS NOT NULL AND block_end_time <= CURRENT_TIMESTAMP
                RETURNING user_id
            """)
            
            removed_blocks = cur.fetchall()
            conn.commit()
            
            logger.info(f"{len(removed_blocks)} kullanıcının engeli kaldırıldı")
            
    except Exception as e:
        logger.error(f"Süresi dolan engeller kaldırılırken hata: {e}")
    
    finally:
        conn.close()


# Gruplar için chat_id'ler
GROUP_CHAT_IDS = [
    "-1002406569797",  # Grup 1'in chat_id'si
    "-1002292282278",
    "-1002495730121",
    "-1002474536599"   # Grup 2'nin chat_id'si
]

async def send_message_to_group_users(application, message_text):
    """
    Belirtilen mesajı tüm grup üyelerine gönderir.
    
    Args:
        application: Telegram bot application
        message_text (str): Gönderilecek mesaj metni
    """
    for chat_id in GROUP_CHAT_IDS:
        try:
            await application.bot.send_message(
                chat_id=chat_id,
                text=message_text,
                parse_mode="Markdown"
            )
            logger.info(f"Mesaj {chat_id} grubuna gönderildi")
        except Exception as e:
            logger.error(f"Mesaj gönderilirken hata oluştu (chat_id: {chat_id}): {e}")

async def send_security_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    /uyari komutu ile güvenlik mesajını manuel gönderir.
    """
    user_id = update.effective_user.id
    
    # Veritabanından admin kontrolü
    if await is_admin(user_id):
        application = context.application  # Güncelleme: update.application yerine context.application kullanıldı
        security_message = """📢 **Dikkat! Dolandırıcılara Karşı Uyanık Olun!**
Değerli üyeler,

🚨 **Özel mesajlara dikkat edin!** Bilinmeyen kişilerden gelen linkleri açmayın, sizden kişisel bilgilerinizi isteyenlere itibar etmeyin.

🚨 **Grup içi üye çekme faaliyetlerine karşı dikkatli olun!** Eğer biri sizi farklı bir gruba katılmaya zorluyor veya ısrarla kendi grubunu övüyorsa, bu kişileri bize bildirin.

🚨 **Dolandırıcılara karşı uyanık olun!** Kolay kazanç vaat edenler, yatırım teklifleri sunanlar ya da sahte satış yapanlar genellikle dolandırıcıdır.

📢 **Şüpheli bir durumla karşılaşırsanız, hemen yöneticilere bildirin!** Güvende kalmak için birlikte hareket edelim.

⚠️ **KANAL TİCARET KESİNLİKLE YASAKTIR!** KESİNLİKLE TARAFIMIZCA TİCARET YOKTUR!!! Birileri Bizim Adımıza Yazarsa İtibar Etmeyin!!!

Teşekkürler, iyi sohbetler! 🚀
"""
        await send_message_to_group_users(application, security_message)
        await update.message.reply_text("Güvenlik mesajı başarıyla gönderildi!")
    else:
        await update.message.reply_text("Bu komutu kullanma yetkiniz yok.")

async def uyari2(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    /uyari2 komutu ile ticaret uyarısı mesajını manuel gönderir.
    """
    user_id = update.effective_user.id
    
    # Veritabanından admin kontrolü
    if await is_admin(user_id):
        application = context.application  # Güncelleme: update.application yerine context.application kullanıldı
        trade_warning_message = """🚨 Ticarete karşı önleminizi kendiniz alın! Unutmayın, sanal ortamda kanal aramak ve çözdüğünüzü sanmak, paranızı kaybetmenize neden olacaktır. Dikkatli olun ve tekliflere güvenmeyin!
"""
        await send_message_to_group_users(application, trade_warning_message)
        await update.message.reply_text("Ticaret uyarısı mesajı başarıyla gönderildi!")
    else:
        await update.message.reply_text("Bu komutu kullanma yetkiniz yok.")
        
async def duyuru(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Adminlerin duyuru yapmasını sağlayan komut. Mesajlar MarkdownV2 formatında gönderilir."""
    try:
        # Kullanıcı kimliğini al ve admin kontrolü yap
        user_id = update.effective_user.id
        is_admin = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)
        
        if not is_admin:
            await update.message.reply_text("Bu komutu kullanma yetkiniz yok.")
            return

        # Duyuru mesajını ham haliyle al (satır sonları ve formatlama korunarak)
        full_message = update.message.text
        message = full_message.replace("/duyuru", "").strip()
        
        if not message:
            await update.message.reply_text("Lütfen duyuru mesajını belirtin.")
            return

        # MarkdownV2 için özel karakterleri escape et
        # Bu, mesajın MarkdownV2 tarafından doğru parse edilmesini sağlar
        special_chars = r"_*[]()~`>#+-=|{}.!"
        for char in special_chars:
            message = message.replace(char, f"\\{char}")

        # Mesajı her gruba MarkdownV2 formatında gönder
        for chat_id in GROUP_CHAT_IDS:
            try:
                await context.bot.send_message(chat_id=chat_id, text=message, parse_mode="MarkdownV2")
            except telegram.error.BadRequest as e:
                if "can't parse entities" in str(e).lower():
                    await update.message.reply_text(
                        "Mesaj formatında hata var. Lütfen özel karakterleri kontrol edin (örn: \\* \\_ \\[ \\])."
                    )
                    return
                else:
                    raise

        # Başarı bildirimi
        await update.message.reply_text("Duyuru başarıyla gönderildi.")
    
    except Exception as e:
        await update.message.reply_text(f"Bir hata oluştu: {str(e)}")

async def block_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kullanıcıyı engeller (block eder)."""
    # Komutu çalıştıran kişinin bilgileri
    blocking_user_id = update.effective_user.id
    
    # Komut argümanlarını analiz et
    args = context.args
    if not args or not args[0].isdigit():
        await update.message.reply_text("Kullanım: /block [kullanıcı_id] [süre_gün_olarak (isteğe bağlı)] [sebep (isteğe bağlı)]")
        return
        
    # Engellenecek kullanıcı ID'si
    user_id = int(args[0])
    
    # Kendi kendini engellemesini önle
    if user_id == blocking_user_id:
        await update.message.reply_text("Kendinizi engelleyemezsiniz.")
        return
    
    # İsteğe bağlı süre ve sebep parametrelerini işle
    block_duration = None
    reason = None
    
    if len(args) > 1 and args[1].isdigit():
        block_duration = int(args[1])
        reason = " ".join(args[2:]) if len(args) > 2 else None
    else:
        reason = " ".join(args[1:]) if len(args) > 1 else None
    
    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        with conn.cursor() as cur:
            # Kullanıcı zaten engelli mi kontrol et
            cur.execute("""
                SELECT 1 FROM blocked_users 
                WHERE user_id = %s
            """, (user_id,))
            
            if cur.fetchone():
                await update.message.reply_text(f"Kullanıcı ID: {user_id} zaten engellenmiş.")
                return
            
            # Engelleme bitiş zamanını hesapla (eğer süre belirtildiyse)
            block_end_time = None
            if block_duration:
                block_end_time = datetime.now(timezone.utc) + timedelta(days=block_duration)
            
            # Kullanıcıyı engelle
            cur.execute("""
                INSERT INTO blocked_users 
                (user_id, blocked_by_user_id, reason, block_end_time) 
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id) DO NOTHING
            """, (user_id, blocking_user_id, reason, block_end_time))
            
            conn.commit()
            
            # Engelleme mesajını oluştur
            if block_duration:
                response = f"Kullanıcı ID: {user_id} {block_duration} gün süreyle engellendi."
            else:
                response = f"Kullanıcı ID: {user_id} süresiz olarak engellendi."
                
            if reason:
                response += f"\nSebep: {reason}"
                
            response += "\nKullanıcı artık komut yazamayacak."
            await update.message.reply_text(response)
            
            # Engellenmiş kullanıcıya bildirim göndermeyi düşünebilirsiniz
            try:
                await context.bot.send_message(
                    chat_id=user_id, 
                    text=f"Bir yönetici tarafından engellendiniz. {f'Sebep: {reason}' if reason else ''}"
                )
            except Exception:
                # Kullanıcıya mesaj gönderilemezse (bot engellenmiş olabilir) sessizce devam et
                pass
    
    except Exception as e:
        logger.error(f"Kullanıcı engellenirken hata: {e}")
        await update.message.reply_text("Bir hata oluştu. Lütfen tekrar deneyin.")
    
    finally:
        conn.close()

async def reset_joint_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tüm kullanıcıların günlük ve toplam joint istatistiklerini sıfırlar."""
    user_id = update.effective_user.id
    is_admin = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)
    
    if not is_admin:
        await update.message.reply_text("Bu komutu kullanmaya yetkiniz yok.")
        return
    
    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        # Reset için onay isteme
        if not context.args:
            keyboard = [
                [InlineKeyboardButton("Günlük İstatistikleri Sıfırla", callback_data="reset_daily")],
                [InlineKeyboardButton("Toplam İstatistikleri Sıfırla", callback_data="reset_total")],
                [InlineKeyboardButton("Tüm İstatistikleri Sıfırla", callback_data="reset_all")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "⚠️ DİKKAT: Bu işlem seçilen istatistikleri tamamen sıfırlayacaktır!\n\n"
                "Hangi istatistikleri sıfırlamak istiyorsunuz?",
                reply_markup=reply_markup
            )
            return
        
        # Direkt reset komutu kullanıldıysa
        reset_type = context.args[0].lower()
        with conn.cursor() as cur:
            if reset_type == "daily":
                cur.execute("UPDATE joint_tracker SET daily_count = 0")
                message = "Tüm kullanıcıların günlük joint sayıları sıfırlandı."
            elif reset_type == "total":
                cur.execute("UPDATE joint_tracker SET total_count = 0")
                message = "Tüm kullanıcıların toplam joint sayıları sıfırlandı."
            elif reset_type == "all":
                cur.execute("UPDATE joint_tracker SET daily_count = 0, total_count = 0")
                message = "Tüm kullanıcıların günlük ve toplam joint sayıları sıfırlandı."
            else:
                await update.message.reply_text("Geçersiz komut. Kullanım: /resetjoint [daily|total|all]")
                return
            
            conn.commit()
            await update.message.reply_text(f"✅ {message}")
            
    except Exception as e:
        logger.error(f"İstatistik sıfırlama hatası: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen tekrar deneyin.")
        conn.rollback()
    
    finally:
        conn.close()
        
async def set_total_joints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    is_admin = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)
    
    if not is_admin:
        await update.message.reply_text("Bu komutu kullanmaya yetkiniz yok.")
        return
    
    if not context.args:
        await update.message.reply_text("Kullanım: /settotal [yeni_değer]")
        return
    
    try:
        new_value = int(context.args[0])
        if new_value < 0:
            await update.message.reply_text("Negatif değer giremezsiniz.")
            return
    except ValueError:
        await update.message.reply_text("Geçerli bir sayı giriniz.")
        return
    
    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        with conn.cursor() as cur:
            # Önce görsel istatistikleri güncelleyelim
            cur.execute("""
                SELECT SUM(total_count) FROM joint_tracker
            """)
            current_sum = cur.fetchone()[0] or 0
            
            # Eğer toplam değişecekse, farkı hesaplayıp tüm kullanıcıların değerlerini orantılı olarak güncelleyelim
            if current_sum > 0 and current_sum != new_value:
                # Global_stats tablosunu oluştur/güncelle
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS global_stats (
                        key VARCHAR(50) PRIMARY KEY,
                        value INTEGER DEFAULT 0
                    )
                """)
                
                # Toplam değeri güncelle
                cur.execute("""
                    INSERT INTO global_stats (key, value) 
                    VALUES ('total_joints', %s)
                    ON CONFLICT (key) DO UPDATE SET value = %s
                """, (new_value, new_value))
                
                conn.commit()
                await update.message.reply_text(f"✅ Toplam joint sayısı {new_value} olarak güncellendi.")
            else:
                # Eğer hiç joint yoksa veya değer aynıysa, sadece global değeri güncelle
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS global_stats (
                        key VARCHAR(50) PRIMARY KEY,
                        value INTEGER DEFAULT 0
                    )
                """)
                
                cur.execute("""
                    INSERT INTO global_stats (key, value) 
                    VALUES ('total_joints', %s)
                    ON CONFLICT (key) DO UPDATE SET value = %s
                """, (new_value, new_value))
                
                conn.commit()
                await update.message.reply_text(f"✅ Toplam joint sayısı {new_value} olarak güncellendi.")
    
    except Exception as e:
        logger.error(f"Toplam joint güncelleme hatası: {e}")
        await update.message.reply_text(f"Bir hata oluştu: {str(e)}")
        conn.rollback()
    
    finally:
        conn.close()

# Callback fonksiyonu
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tüm buton callback'lerini işler."""
    query = update.callback_query
    await query.answer()  # Callback'i hızlıca yanıtla
    
    data = query.data
    user_id = update.effective_user.id
    is_admin = user_id == BOT_OWNER_ID or is_admin_in_db(user_id)
    
    try:
        # Admin yetkisi gerektiren işlemler
        if data.startswith("sil_") or data.startswith("reset_"):
            if not is_admin:
                await query.answer("Bu işlemi yapmaya yetkiniz yok.", show_alert=True)
                return
                
            # Kullanıcı silme işlemi
            if data.startswith("sil_"):
                target_id = data.split("_")[1]
                conn = get_database_connection()
                if not conn:
                    await query.edit_message_text("Veritabanına bağlanırken bir hata oluştu.")
                    return
                
                try:
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM joint_tracker WHERE user_id = %s", (target_id,))
                        conn.commit()
                        await query.edit_message_text(f"✅ Kullanıcı {target_id} joint listesinden silindi.")
                
                except Exception as e:
                    logger.error(f"Kullanıcı silme hatası: {e}")
                    await query.edit_message_text("Bir hata oluştu, lütfen tekrar deneyin.")
                    conn.rollback()
                
                finally:
                    conn.close()
            
            # İstatistik sıfırlama işlemleri
            elif data.startswith("reset_"):
                reset_type = data.split("_")[1]
                conn = get_database_connection()
                if not conn:
                    await query.edit_message_text("Veritabanına bağlanırken bir hata oluştu.")
                    return
                
                try:
                    with conn.cursor() as cur:
                        if reset_type == "daily":
                            cur.execute("UPDATE joint_tracker SET daily_count = 0")
                            message = "Tüm kullanıcıların günlük joint sayıları sıfırlandı."
                        elif reset_type == "total":
                            cur.execute("UPDATE joint_tracker SET total_count = 0")
                            message = "Tüm kullanıcıların toplam joint sayıları sıfırlandı."
                        elif reset_type == "all":
                            cur.execute("UPDATE joint_tracker SET daily_count = 0, total_count = 0")
                            message = "Tüm kullanıcıların günlük ve toplam joint sayıları sıfırlandı."
                        
                        conn.commit()
                        await query.edit_message_text(f"✅ {message}")
                
                except Exception as e:
                    logger.error(f"İstatistik sıfırlama hatası: {e}")
                    await query.edit_message_text("Bir hata oluştu, lütfen tekrar deneyin.")
                    conn.rollback()
                
                finally:
                    conn.close()
        
        # Strain bilgi menüsü
        elif data == "strain_info":
            await query.message.reply_text(
                "Bir strain adı girmek için /strain komutunu kullanın.\n"
                "Örnek: /strain Blue Dream"
            )

        elif data == "strain_compare":
            await query.message.reply_text(
                "İki straini karşılaştırmak için /karsilastir komutunu kullanın.\n"
                "Örnek: /karsilastir Blue Dream vs Jack Herer"
            )

        elif data == "ask_question":
            await query.message.reply_text(
                "Detaylı bir soru sormak için /sor komutunu kullanın.\n"
                "Örnek: /sor Cannabis yetiştirme teknikleri nelerdir?"
            )

        elif data == "premium_menu":
            # Premium menü fonksiyonu çağrılıyor (kodunuzda tanımlanmış olmalı)
            from menu_handlers import premium_menu
            await premium_menu(update, context)

        elif data == "back_to_main":
            # Ana menü başlatma (kodunuzda tanımlanmış olmalı)
            from menu_handlers import start
            await start(update, context)

        elif data == "balance_request":
            # Bakiye talebi işleme (kodunuzda tanımlanmış olmalı)
            from balance_handlers import request_balance
            await request_balance(update, context)

        elif data.startswith("request_balance_"):
            # Bakiye talebi işleme (kodunuzda tanımlanmış olmalı)
            from balance_handlers import handle_balance_request
            await handle_balance_request(update, context)

        elif data == "account_info":
            # Hesap bilgisi gösterme (kodunuzda tanımlanmış olmalı)
            from account_handlers import account_info
            await account_info(update, context)

        elif data.startswith("buy_premium_"):
            # Premium satın alma işlemi (kodunuzda tanımlanmış olmalı)
            from premium_handlers import buy_premium
            package = data.replace("buy_premium_", "")
            success, message = await buy_premium(user_id, package)

            await query.message.reply_text(f"✅ {message}" if success else f"❌ {message}")
            if success:
                from menu_handlers import premium_menu
                await premium_menu(update, context)

        elif data == "admin_panel":
            # Admin paneli (kodunuzda tanımlanmış olmalı)
            from admin_handlers import admin_panel, is_admin
            if is_admin(user_id):
                await admin_panel(update, context)
            else:
                await query.answer("Bu özelliğe erişim yetkiniz bulunmuyor.", show_alert=True)

        elif data == "admin_balance_requests":
            # Bakiye talepleri listesi (kodunuzda tanımlanmış olmalı)
            from admin_handlers import list_balance_requests
            await list_balance_requests(update, context)

        elif data.startswith("approve_balance_"):
            # Bakiye talebini onaylama (kodunuzda tanımlanmış olmalı)
            from admin_handlers import approve_balance_request
            await approve_balance_request(update, context)

    except Exception as e:
        logger.error(f"Button callback işlemi sırasında hata: {e}", exc_info=True)
        await query.message.reply_text("⚠️ Bir hata oluştu, lütfen tekrar deneyin.")

async def unblock_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kullanıcının engelini kaldırır (unblock eder)."""
    # Komutu çalıştıran kişinin bilgileri
    blocking_user_id = update.effective_user.id
    
    # Komuttan argümanları al
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Kullanım: /unblock [kullanıcı_id]")
        return
        
    # Engeli kaldırılacak kullanıcı ID'si
    user_id = int(context.args[0])
    
    conn = get_database_connection()
    if not conn:
        await update.message.reply_text("Veritabanına bağlanırken bir hata oluştu.")
        return
    
    try:
        with conn.cursor() as cur:
            # Kullanıcı engelli mi kontrol et
            cur.execute("""
                SELECT 1 FROM blocked_users 
                WHERE user_id = %s
            """, (user_id,))
            
            if not cur.fetchone():
                await update.message.reply_text(f"Kullanıcı ID: {user_id} zaten engellenmemiş.")
                return
            
            # Kullanıcı engelini kaldır
            cur.execute("""
                DELETE FROM blocked_users 
                WHERE user_id = %s
            """, (user_id,))
            conn.commit()
            
            response = f"Kullanıcı ID: {user_id} engeli kaldırıldı. Artık komut yazabilir."
            await update.message.reply_text(response)
    
    except Exception as e:
        logger.error(f"Kullanıcı engelini kaldırırken hata: {e}")
        await update.message.reply_text("Bir hata oluştu. Lütfen tekrar deneyin.")
    
    finally:
        conn.close()


async def get_chat_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Kullanıcının chat ID'sini döner.
    """
    try:
        chat_id = update.effective_chat.id
        await update.message.reply_text(f"Bu sohbetin ID'si: {chat_id}")
        logger.info(f"Chat ID gönderildi: {chat_id}")
    except Exception as e:
        logger.error(f"Chat ID alınırken hata oluştu: {e}")
        await update.message.reply_text("Bir hata oluştu, lütfen tekrar deneyin.")



async def reset_memory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Kullanıcının hafızasını sıfırlar.
    """
    user_id = update.message.from_user.id
    
    # Hafızayı global_manager ile sıfırla
    global_manager.conversation_memory[user_id] = []
    
    await update.message.reply_text(
        "Hafızayı sıfırladım kanka, yeni bir sayfa açalım! 🌿"
    )


# Logger ayarları
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log")
    ]
)

logger = logging.getLogger(__name__)

def main():
    try:
        logger.info("Bot startup process started")

        # Veritabanı tablolarını oluştur ve kontrol et
        logger.info("Veritabanı tabloları oluşturuluyor...")

        # Ana veritabanı tablolarını oluştur
        if not init_database():
            logger.error("Ana veritabanı tabloları oluşturulamadı!")
            return
        logger.info("Ana veritabanı tabloları başarıyla oluşturuldu")

        # Balance sistem tablolarını oluştur
        if not init_balance_system():
            logger.error("Balance sistem tabloları oluşturulamadı!")
            return
        logger.info("Balance sistem tabloları başarıyla oluşturuldu")

        # Admin sistemini başlat
        if not init_admin_system():
            logger.error("Admin sistemi başlatılamadı!")
            return
        logger.info("Admin sistemi başarıyla başlatıldı")

        # Veritabanı kontrolleri tamamlandı, bot başlatılıyor
        logger.info("Tüm veritabanı sistemleri hazır")

        # Telegram bot application initialization with updated timeout configuration
        application = (
            Application.builder()
            .token(BOT_CONFIG['TELEGRAM_BOT_TOKEN'])
            .get_updates_read_timeout(30)
            .get_updates_connect_timeout(30)
            .build()
        )
        logger.info("Telegram bot application initialized successfully")

        # Command Handlers
        command_handlers = [
            (CommandHandler, "start", start),
            (CommandHandler, "blocklist", check_blocked_users),
            (CommandHandler, "sor", handle_sor),
            (CommandHandler, "strain", strain_command),
            (CommandHandler, "karsilastir", handle_karsilastir),
            (CommandHandler, "tarif", handle_tarif),
            (CommandHandler, "premium", premium_menu),
            (CommandHandler, "account", account_info),
            (CommandHandler, "initdb", initdb),
            (CommandHandler, "restart", restart_bot),
            (CommandHandler, "reset", reset_memory),
            (CommandHandler, "resetlimits", reset_limits),
            (CommandHandler, "chatid", get_chat_id),
            (CommandHandler, "setupadmin", setup_admin),
            (CommandHandler, "addadmin", add_admin),
            (CommandHandler, "removeadmin", remove_admin),
            (CommandHandler, "listadmins", list_admins),
            (CommandHandler, "add_balance", admin_add_balance),
            (CommandHandler, "joint", record_joint),
            (CommandHandler, "joints", show_all_joints),
            (CommandHandler, "resetjoint", reset_joint_stats),
            (CommandHandler, "settotal", set_total_joints),
            (CommandHandler, "kapak", record_kapak),
            (CommandHandler, "kapaks", show_all_kapaks),            
            (CommandHandler, "block", block_user),
            (CommandHandler, "unblock", unblock_user),
            (CommandHandler, "sil", remove_user),
            (CommandHandler, "uyari", send_security_message),
            (CommandHandler, "uyari2", uyari2),
            (CommandHandler, "duyuru", duyuru)
        ]

        # Add Command Handlers
        for handler_type, command, handler_function in command_handlers:
            application.add_handler(handler_type(command, handler_function))

        # Balance System Handlers
        application.add_handler(CallbackQueryHandler(handle_balance_request, pattern="^request_balance_"))
        application.add_handler(CallbackQueryHandler(list_balance_requests, pattern="^list_balance_requests$"))
        application.add_handler(CallbackQueryHandler(approve_balance_request, pattern="^approve_balance_"))
        application.add_handler(CallbackQueryHandler(reject_balance_request, pattern="^reject_balance_"))

        # Callback Query Handler
        application.add_handler(CallbackQueryHandler(button_handler, pattern="^sil_"))
        application.add_handler(CallbackQueryHandler(button_callback))

        # Message Handlers with Specific Filters
        application.add_handler(MessageHandler(
            filters.REPLY & ~filters.COMMAND, 
            handle_reply
        ))

        application.add_handler(MessageHandler(
            # Handle photos in both private and group chats
            filters.PHOTO, 
            handle_photo
        ))

        # Fallback Message Handler (should be the last one)
        application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, 
            handle_all_messages
        ))

        logger.info("All handlers configured successfully")

        # Start polling with updated configuration
        application.run_polling(
            allowed_updates=Update.ALL_TYPES, 
            drop_pending_updates=True
        )

    except Exception as e:
        logger.critical(f"Critical error during bot startup: {e}", exc_info=True)
        try:
            if 'application' in locals():
                asyncio.run(send_error_notification(str(e)))
        except Exception:
            pass

    finally:
        logger.info("Bot shutdown process completed")


async def send_error_notification(error_message):
    """
    Send an error notification to the bot owner or a designated error log channel
    """
    try:
        bot_owner_id = BOT_CONFIG['BOT_OWNER_ID']
        error_notification = (
            f"🚨 Bot Startup Error 🚨\n"
            f"An error occurred during bot initialization:\n"
            f"{error_message}"
        )
        # Implement error notification logic here
    except Exception as e:
        logger.error(f"Error sending error notification: {e}")

if __name__ == '__main__':
    main()