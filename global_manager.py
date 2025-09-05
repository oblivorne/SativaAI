# global_manager.py
from collections import defaultdict, deque
from config import BOT_CONFIG
import logging
from datetime import date

# Logging konfigürasyonu
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GlobalManager:
    _instance = None
    
    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        # Global değişkenler için varsayılan değerler
        self.user_warnings = defaultdict(int)
        self.conversation_memory = defaultdict(lambda: deque(maxlen=BOT_CONFIG['LIMITS']['MAX_MEMORY_LENGTH']))
        self.active_conversations = {}
        self.user_daily_questions = defaultdict(lambda: defaultdict(int))
        
        # Konfigürasyondan gelen limits
        self.max_memory_length = BOT_CONFIG['LIMITS']['MAX_MEMORY_LENGTH']
        self.daily_question_limit = BOT_CONFIG['LIMITS']['DAILY_QUESTION_LIMIT']
    
    def manage_conversation_memory(self, user_id, message=None):
        """Konuşma hafızasını yönet"""
        if message:
            self.conversation_memory[user_id].append(message)
    
    def get_conversation_memory(self, user_id):
        """Kullanıcının konuşma hafızasını döner"""
        return list(self.conversation_memory.get(user_id, []))

    def get_conversation_history(self, user_id, limit=None):
        """
        Belirli bir kullanıcının konuşma geçmişini döndürür.
        
        Args:
            user_id (int): Kullanıcı ID'si
            limit (int, optional): Döndürülecek maksimum mesaj sayısı
        
        Returns:
            list: Konuşma geçmişi mesajları
        """
        history = self.get_conversation_memory(user_id)
        if limit is not None:
            return history[-limit:]
        return history

    def is_conversation_active(self, user_id: int) -> bool:
        """Kullanıcının aktif bir konuşması olup olmadığını kontrol eder"""
        return user_id in self.active_conversations

    def get_conversation_context(self, user_id: int) -> dict:
        """Kullanıcının konuşma bağlamını döner"""
        return self.active_conversations.get(user_id, {})

    def set_conversation_context(self, user_id: int, context: dict):
        """Kullanıcının konuşma bağlamını ayarlar"""
        self.active_conversations[user_id] = context

    def clear_conversation_context(self, user_id: int):
        """Kullanıcının konuşma bağlamını temizler"""
        if user_id in self.active_conversations:
            del self.active_conversations[user_id]

    def increment_user_warning(self, user_id: int):
        """Kullanıcının uyarı sayısını artırır"""
        self.user_warnings[user_id] += 1
        logger.info(f"User {user_id} warning count increased to {self.user_warnings[user_id]}")

    def get_user_warnings(self, user_id: int) -> int:
        """Kullanıcının uyarı sayısını döner"""
        return self.user_warnings.get(user_id, 0)

    def reset_user_warnings(self, user_id: int):
        """Kullanıcının uyarı sayısını sıfırlar"""
        if user_id in self.user_warnings:
            del self.user_warnings[user_id]
            logger.info(f"Warnings reset for user {user_id}")

    def increment_daily_questions(self, user_id: int):
        """Kullanıcının günlük soru sayısını artırır"""
        today = date.today()
        self.user_daily_questions[user_id][today] += 1

    def get_daily_questions(self, user_id: int) -> int:
        """Kullanıcının günlük soru sayısını döner"""
        today = date.today()
        return self.user_daily_questions[user_id][today]

    def reset_daily_questions(self, user_id: int):
        """Kullanıcının günlük soru sayısını sıfırlar"""
        today = date.today()
        if user_id in self.user_daily_questions and today in self.user_daily_questions[user_id]:
            del self.user_daily_questions[user_id][today]

    def check_daily_question_limit(self, user_id: int) -> bool:
        """Kullanıcının günlük soru limitini kontrol eder"""
        return self.get_daily_questions(user_id) < self.daily_question_limit

    def can_ask_question(self, user_id: int) -> bool:
        """Kullanıcının soru sorma hakkı olup olmadığını kontrol eder"""
        return self.check_daily_question_limit(user_id)

    def get_remaining_questions(self, user_id: int) -> int:
        """Kullanıcının kalan soru hakkını döner"""
        return max(0, self.daily_question_limit - self.get_daily_questions(user_id))

    def get_character_name(self):
        """Bot karakterinin adını döner"""
        try:
            return BOT_CONFIG['BEHAVIOR']['CHARACTER_NAME']
        except KeyError:
            logger.error("CHARACTER_NAME not found in BOT_CONFIG")
            return "Bot"

# Global değişkenlere erişim için singleton örneği
global_manager = GlobalManager()