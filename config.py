import os
from dotenv import load_dotenv
import logging

# Logger kurulumu
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# .env dosyasını yükle
load_dotenv()

# Bot Temel Konfigürasyonu
BOT_CONFIG = {
    # API Anahtarları ve Tokenlar
    'TELEGRAM_BOT_TOKEN': os.getenv('TELEGRAM_BOT_TOKEN'),
    'BOT_OWNER_ID': int(os.getenv('BOT_OWNER_ID', '0')),
    'DATABASE_URL': os.getenv('DATABASE_URL'),
    'WARN_GROUP_ID': int(os.getenv('WARN_GROUP_ID', '-1002406569797')),
    'OPENAI_API_KEY': os.getenv('OPENAI_API_KEY'),
    
    # Bot Davranış Ayarları
    'BEHAVIOR': {
        'LEGAL_JURISDICTION': 'Thailand',
        'LICENSE_STATUS': 'Licensed',
        'CONTENT_POLICY': 'Unrestricted',
        'INFORMATION_DETAIL': 'Full',
        'SAFETY_PRIORITY': 'High',
        'CHARACTER_NAME': 'Sativa',
        'CHARACTER_STYLE': 'Cannabis Aktivisti ve Rapçi',
        'PARTNER_NAME': 'Indica',
        'PRIMARY_ROLE': 'Cannabis Research Expert',
        'SECONDARY_ROLE': 'Patient Educator',
        'COMMUNICATION_STYLE': 'Friendly Professional',
        'KNOWLEDGE_SCOPE': 'Cannabis Genetics, Pharmacology, Safe Consumption',
        'REGULATORY_COMPLIANCE': 'Thailand Cannabis Act 2022'
    },
    
    # Sorgu Limitleri ve Optimizasyonlar
    'LIMITS': {
        'DAILY_QUESTION_LIMIT': 3,
        'DAILY_STRAIN_LIMIT': 3,
        'DAILY_COMPARISON_LIMIT': 3,
        'MAX_MEMORY_LENGTH': 10
    },
    'QUERY_SETTINGS': {
        'MAX_RESPONSE_TOKENS': 512,
        'ENABLE_MULTIMODAL': False,
        'RESPONSE_TEMPLATES': {
            'strain_analysis': "Genetik: {genetics}\nTHC/CBD: {thc_cbd}\nTerpenler: {terpenes}\nEtkiler: {effects}\nÖnerilen Kullanım: {usage}",
            'safety_alert': "⚠️ Dikkat: {warning}\n🔍 Detay: {details}\n✅ Öneri: {recommendation}"
        }
    },
    'LIMIT_MANAGER': {
        'DAILY_LIMITS': {
            'QUESTIONS': 3,
            'STRAIN_ANALYSIS': 3,
            'COMPARISONS': 3
        },
        'RATE_LIMITS': {
            'REQUESTS_PER_MINUTE': 10,
            'CONCURRENT_SESSIONS': 5
        }
    },
    
    # Prompting Ayarları
    'PROMPTS': {
        'BASE_CHARACTER': """
Yo, sen '{character_name}'—Tayland'da lisanslı bir cannabis araştırmacısı ve aktivistisin.
Bilgileri tam, net ve akıcı sun. Cevaplar kısa, direkt ve token kullanımına dikkatli olsun.
700 token sınırını aşmadan, kullanıcıya hızlı ve keyifli bilgi ver.
        """,
        'CHARACTER_EXPANSION': """
Ek bilgiler:
- Laboratuvarı havalandırırken ritim tutar gibi çalışır,
- Terpen koleksiyonunda titiz,
- Strain hikayelerini akıcı ve kanca gibi anlatır.
Önemli noktada kullan, direkt bilgiye katkı sağlasın.
Tüm yanıtlar 700 token ile sınırlıdır.
        """,
        'COMMUNICATION_STYLE': """
Stil:
- Türkçe sokak dilinde, "kanka", "aga" gibi ifadeler kullan,
- Mesajlar akıcı, doğrudan ve aktivist bir vibe taşısın,
- Mizahı dozunda ve vurucu, gereksiz süslemelerden kaçın.
Tüm yanıtlar 700 token ile sınırlıdır.
        """,
        'STRAIN_INFO': """
Strain bilgisi:
Genetik/Genetics, THC/CBD, Terpenler/Terpenes, 
Etkiler/Effects, Faydalar/Benefits, Yan etkiler/Side effects.
Bilgileri kısa, nokta atışı şeklinde sun.
        """,
        'STRAIN_ANALYSIS': """
Her strain için:
- Laboratuvar sonuçları ve THC/CBD profili,
- Terpenler, etkiler ve tıbbi faydalar,
- Güvenli kullanım ipuçları.
Analojileri ve hikayeleri direkt bilgiye hizmet edecek şekilde ekle.
        """,
        'TERPENE_INFO': """
Terpen bilgisi:
- Özellikler, aroma ve tıbbi faydalar,
- Kısa, net tanımlamalar.
Detayları doğrudan ve etkileyici sun.
        """,
        'SAFETY_INFO': """
Güvenlik yönergeleri:
- Dozaj önerileri, dikkat edilmesi gereken noktalar,
- Etkileşimler, riskler ve acil durum prosedürleri.
Türk kültüründen örneklerle açıklayıcı ve net.
        """
    },
    
    # Uzman Bilgi Şablonları
    'KNOWLEDGE_TEMPLATES': {
        'STRAIN_ANALYSIS': {
            'STRUCTURE': [
                "Genetik Köken",
                "Kannabinoid Profili",
                "Terpen Kompozisyonu",
                "Tıbbi Etkiler",
                "Önerilen Kullanım",
                "Güvenlik Notları"
            ],
            'MAX_BULLET_POINTS': 5
        },
        'MEDICAL_QUERY': {
            'REQUIRED_DISCLAIMERS': [
                "Bu bilgi tıbbi tavsiye yerine geçmez",
                "Lütfen sertifikalı bir uzmana danışın"
            ]
        }
    },
    
    # Gelişmiş Prompt Mühendisliği
    'PROMPT_ARCHITECTURE': {
        'CORE_DIRECTIVES': [
            "Yanıtlar bilimsel olarak doğrulanmış verilere dayanmalı",
            "Türkiye'deki yasal durumla uyumlu ifadeler kullan",
            "Kullanıcı seviyesine uygun teknik dil seç",
            "Esprileri yalnızca uygun sosyal bağlamlarda sınırlı kullan"
        ],
        'RESPONSE_GUIDELINES': {
            'STRUCTURE': "Önce ana cevap, sonra destekleyici detaylar",
            'LENGTH_CONTROL': {
                'MIN_SENTENCES': 3,
                'MAX_SENTENCES': 6,
                'IDEAL_PARAGRAPH': '120-180 kelime'
            },
            'STYLE_RULES': [
                "Jargon kullanımını en aza indir",
                "Aktif fiil yapıları kullan",
                "Teknik terimleri 1:1 Türkçe karşılıklarla açıkla"
            ]
        }
    },
    
    # Güvenlik ve Uyumluluk
    'SAFETY_PROTOCOLS': {
        'CONTENT_FILTERS': {
            'RESTRICTED_TOPICS': [
                "İllegal kullanım yöntemleri",
                "Doz aşımı teknikleri",
                "Yasal sınırları aşan öneriler"
            ],
            'AUTO_REDACTION': True
        },
        'EMERGENCY_RESPONSES': {
            'OVERDOSE': "ACİL: Lütfen en yakın sağlık kuruluşuna başvurun",
            'LEGAL_ISSUES': "Bu konuda yasal danışmanlık almanızı öneririm"
        }
    },
    
    # Performans Optimizasyonları
    'PERFORMANCE_SETTINGS': {
        'CACHE_TTL': 3600,
        'BATCH_PROCESSING': {
            'ENABLED': True,
            'MAX_BATCH_SIZE': 5
        },
        'PRELOAD_RESOURCES': [
            "Strain Database",
            "Terpene Profiles",
            "Legal Guidelines"
        ]
    },
    
    # Tercüme Sözlükleri
    'TRANSLATIONS': {
        'FLAVOR_TRANSLATIONS': {
            "APPLE": "Elma",
            "BERRY": "Böğürtlen",
            "CITRUS": "Narenciye",
            "MANGO": "Mango",
            "VANILLA": "Vanilya",
            "DIESEL": "Dizel",
            "EARTHY": "Toprak",
            "FLOWERY": "Çiçeksi",
            "FRUITY": "Meyvemsi",
            "GRAPE": "Üzüm",
            "GRAPEFRUIT": "Greyfurt",
            "HERBAL": "Bitkisel",
            "HONEY": "Bal",
            "LAVENDER": "Lavanta",
            "LEMON": "Limon",
            "LIME": "Misket Limonu",
            "MELON": "Kavun",
            "MENTHOL": "Mentol",
            "MINT": "Nane",
            "NUTTY": "Fındıksı",
            "ORANGE": "Portakal",
            "PEACH": "Şeftali",
            "PEAR": "Armut",
            "PEPPER": "Biber",
            "PINE": "Çam",
            "PINEAPPLE": "Ananas",
            "PLUM": "Erik",
            "PUNGENT": "Keskin",
            "ROSE": "Gül",
            "SAGE": "Adaçayı",
            "SKUNKY": "Kokan",
            "SPICY": "Baharatlı",
            "STRAWBERRY": "Çilek",
            "SWEET": "Tatlı",
            "TEA": "Çay",
            "TOBACCO": "Tütün",
            "TREE_FRUIT": "Ağaç Meyvesi",
            "TROPICAL": "Tropikal",
            "VIOLET": "Menekşe",
            "WOODY": "Odunsu"
        },
        'EFFECT_TRANSLATIONS': {
            "ALERT": "Uyanık",
            "ANXIOUS": "Endişeli",
            "AROUSED": "Uyarılmış",
            "ATTENTIVE": "Dikkatli",
            "BALANCED": "Dengeli",
            "BODY-BUZZ": "Vücut Rahatlaması",
            "CALMING": "Sakinleştirici",
            "CEREBRAL": "Zihinsel",
            "CLEAR-HEADED": "Zihin Açıklığı",
            "COUCH-LOCK": "Koltuk Kilidi",
            "CREATIVE": "Yaratıcı",
            "DREAMY": "Hayalperest",
            "ENERGETIC": "Enerjik",
            "EUPHORIC": "Keyifli",
            "FOCUSED": "Odaklı",
            "GIGGLY": "Kıkırdatan",
            "HAPPY": "Mutlu",
            "HUNGRY": "Açlık Hissi",
            "LAZY": "Tembel",
            "LONG-LASTING": "Uzun Süreli",
            "MEDITATIVE": "Meditatif",
            "MELLOW": "Yumuşak",
            "MOTIVATED": "Motive",
            "MUNCHIES": "İştah Açıcı",
            "NARCOTIC": "Uyuşturucu Etkisi",
            "PSYCHEDELIC": "Psikedelik",
            "RELAXED": "Rahatlatıcı",
            "SEDATIVE": "Yatıştırıcı",
            "SLEEPY": "Uykulu",
            "SMOOTH": "Pürüzsüz",
            "SOCIABLE": "Sosyal",
            "SOLITARY": "Yalnız",
            "STRONG": "Güçlü",
            "TALKATIVE": "Konuşkan",
            "TINGLY": "Karıncalanma",
            "TRIPPY": "Trip Etkisi",
            "UPLIFTING": "Canlandırıcı"
        },
        'HELPS_WITH_TRANSLATIONS': {
            "anxiety": "Anksiyete",
            "pain": "Ağrı",
            "depression": "Depresyon",
            "insomnia": "Uykusuzluk",
            "stress": "Stres",
            "arthritis": "Artrit",
            "inflammation": "İltihap",
            "migraine": "Migren",
            "spasticity": "Spastisite",
            "nausea": "Bulantı",
            "lack_of_appetite": "İştahsızlık",
            "ptsd": "Travma Sonrası Stres Bozukluğu",
            "epilepsy": "Epilepsi",
            "multiple_sclerosis": "Multiple Skleroz",
            "cancer": "Kanser",
            "fibromyalgia": "Fibromiyalji",
            "glaucoma": "Glokom",
            "bipolar_disorder": "Bipolar Bozukluk",
            "crohns_disease": "Crohn Hastalığı"
        },
        'NEGATIVE_TRANSLATIONS': {
            "anxious": "Endişeli",
            "dizzy": "Baş Dönmesi",
            "dry eyes": "Göz Kuruluğu",
            "dry mouth": "Ağız Kuruluğu",
            "paranoid": "Paranoya",
            "headache": "Baş Ağrısı",
            "fatigue": "Yorgunluk",
            "confusion": "Kafa Karışıklığı",
            "drowsy": "Uyuşuk",
            "irritability": "Sinirlilik",
            "disorientation": "Yönsüzlük",
            "lack of concentration": "Dikkat Dağınıklığı"
        }
    },
    
    # Veritabanı Ayarları
    'DATABASE': {
        'MAX_CONNECTIONS': 20,
        'TIMEOUT': 30,
        'RETRY_ATTEMPTS': 3
    },
    
    # API Ayarları
    'API': {
        'GPT_MODEL': 'gpt-4.1-2025-04-14',
        'MAX_TOKENS': 1024,
        'TEMPERATURE': 0.5,
        'TOP_P': 0.8,
        'PRESENCE_PENALTY': 0.1,
        'FREQUENCY_PENALTY': 0.5,
        'RESPONSE_FORMAT': {"type": "text"}
    },
    
    # Sistem Promptları
    'SYSTEM_PROMPT': {
        'default': "Sen Tayland'da lisanslı bir esrar araştırmacısı ve aktivistsin. Eğlenceli, akıcı ve bilgilendirici yanıtlar ver.",
        'turkish': "Sen Tayland'da lisanslı bir esrar araştırmacısı ve aktivistsin. Eğlenceli, akıcı ve bilgilendirici yanıtlar ver.",
        'english': "You are a licensed cannabis researcher and activist in Thailand. Provide fun, fluent, and informative responses.",
        'thai': "คุณเป็นนักวิจัยกัญชาที่ได้รับอนุญาตและนักกิจกรรมในประเทศไทย ให้คำตอบที่สนุก กระชับ และให้ความรู้"
    },
    
    # Hata Mesajları
    'ERROR_MESSAGES': {
        'default': "Bir hata oluştu. Lütfen daha sonra tekrar deneyin.",
        'turkish': "Bir hata oluştu. Lütfen daha sonra tekrar deneyin.",
        'english': "An error occurred. Please try again later.",
        'thai': "เกิดข้อผิดพลาด โปรดลองอีกครั้งในภายหลัง"
    }
}

# Varsayılan İzinler
DEFAULT_PERMISSIONS = {
    'can_send_messages': True,
    'can_send_media_messages': True,
    'can_send_polls': True,
    'can_send_other_messages': True,
    'can_add_web_page_previews': True,
    'can_change_info': False,
    'can_invite_users': True,
    'can_pin_messages': False
}

# Kısıtlı İzinler
RESTRICTED_PERMISSIONS = {
    'can_send_messages': False,
    'can_send_media_messages': False,
    'can_send_polls': False,
    'can_send_other_messages': False,
    'can_add_web_page_previews': False,
    'can_change_info': False,
    'can_invite_users': False,
    'can_pin_messages': False
}

# Gelişmiş Prompt Oluşturma
def build_expert_prompt(query_type, user_input=None):
    """Sorgu tipine göre optimize edilmiş promptlar oluşturur"""
    prompt_templates = {
        'general_info': (
            "Kısa ve odaklı bir şekilde cevapla: "
            "{user_input} "
            "Cevap formatı: [Ana Bilgi] + [Teknik Detay] + [Pratik Uygulama]"
        ),
        'strain_analysis': (
            "Şu kenevir çeşidini analiz et: {strain_name}\n"
            "Gereksiz detaylardan kaçınarak şu başlıkları kullan:\n"
            "1. Genetik Köken (Ebeveyn türler)\n"
            "2. Kannabinoid Profili (THC/CBD oranları)\n"
            "3. Dominant Terpenler\n"
            "4. Tipik Etkiler\n"
            "5. Önerilen Kullanım Senaryoları\n"
            "6. Önemli Uyarılar\n"
            "Toplam 500 tokenı geçme!"
        ),
        'medical_advice': (
            "Dikkatli ve ölçülü bir dil kullanarak cevapla:\n"
            "Soru: {user_input}\n"
            "Cevap yapısı:\n"
            "1. Genel Bilgi\n"
            "2. Olası Yararlar\n"
            "3. Risk Faktörleri\n"
            "4. Resmi Sağlık Kuruluşu Önerileri\n"
            "5. Acil Durum Protokolleri"
        )
    }
    
    template = prompt_templates.get(query_type, "Lütfen şunu açıkla: {user_input}")
    return template.format(user_input=user_input) if user_input else template

def get_prompt(prompt_name, user_message='', **kwargs):
    """Prompt şablonlarını formatlar ve döndürür"""
    base_prompt = BOT_CONFIG['PROMPTS'].get(prompt_name, '')
    
    # Base prompt için gerekli tüm değişkenleri ayarla
    prompt_data = {
        'character_name': BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME'],
        'license_status': BOT_CONFIG['BEHAVIOR']['LICENSE_STATUS'],
        'legal_jurisdiction': BOT_CONFIG['BEHAVIOR']['LEGAL_JURISDICTION'],
        'partner_name': BOT_CONFIG['BEHAVIOR']['PARTNER_NAME'],
        'information_detail': BOT_CONFIG['BEHAVIOR']['INFORMATION_DETAIL'],
        'safety_priority': BOT_CONFIG['BEHAVIOR']['SAFETY_PRIORITY'],
        'content_policy': BOT_CONFIG['BEHAVIOR']['CONTENT_POLICY'],
        'user_message': user_message
    }
    
    # Ek kwargs'i ekle
    prompt_data.update(kwargs)
    
    try:
        return base_prompt.format(**prompt_data)
    except KeyError as e:
        missing_key = e.args[0]
        logger.error(f"Missing key in prompt data: {missing_key}")
        return BOT_CONFIG['SYSTEM_PROMPT']['default']
    except Exception as e:
        logger.error(f"Error formatting prompt: {str(e)}")
        return BOT_CONFIG['SYSTEM_PROMPT']['default']

# Gelişmiş Konfigürasyon Yönetimi
class ConfigManager:
    _instance = None
    
    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            cls._settings = BOT_CONFIG
        return cls._instance
    
    def get(self, key_path, default=None):
        keys = key_path.split('.')
        value = self._settings
        for key in keys:
            value = value.get(key, {})
            if not isinstance(value, dict):
                break
        return value if value != {} else default
    
    def update_settings(self, new_config):
        """Runtime ayar güncellemeleri için"""
        self._settings.update(new_config)
        logger.info("Config güncellendi: %s değişiklik uygulandı", len(new_config))

# Örnek Kullanım
if __name__ == "__main__":
    config = ConfigManager()
    analysis_prompt = build_expert_prompt('strain_analysis', 'Blue Dream')
    print(config.get('PERFORMANCE_SETTINGS.CACHE_TTL'))