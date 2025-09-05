import re
from typing import Optional

def extract_strain_name(message: str) -> Optional[str]:
    """Mesajdan strain ismini akıllı şekilde çıkarır"""
    
    # Strain ismi olabilecek kalıpları tanımlayan regex pattern'ler
    strain_patterns = [
        r"(?i)(strain|türü?|çeşidi?|varyete):\s*([a-zA-Z0-9\s\-]+)",  # "strain: Blue Dream"
        r"(?i)([a-zA-Z0-9\s\-]+)\s+(strain|türü|çeşidi|varyete)",     # "Blue Dream strain"
        r"(?i)([a-zA-Z0-9\s\-]+)\s+(?=nasıl|hakkında|nedir)",         # "Blue Dream nasıl"
        r"(?i)([a-zA-Z0-9\s\-]+)\s+(?=thc|cbd|etkisi|özellikleri)",   # "Blue Dream thc"
    ]
    
    # Her pattern'i dene
    for pattern in strain_patterns:
        matches = re.findall(pattern, message)
        if matches:
            # İlk eşleşmeyi al ve temizle
            strain_name = matches[0][1] if isinstance(matches[0], tuple) else matches[0]
            strain_name = clean_strain_name(strain_name)
            if is_valid_strain_name(strain_name):
                return strain_name
    
    # Eğer pattern'ler başarısız olursa, kelimeleri kontrol et
    words = message.split()
    for i in range(len(words)):
        # 1-3 kelimelik kombinasyonları dene
        for length in range(1, 4):
            if i + length <= len(words):
                potential_strain = " ".join(words[i:i+length])
                cleaned_strain = clean_strain_name(potential_strain)
                if is_valid_strain_name(cleaned_strain):
                    return cleaned_strain
    
    return None

def clean_strain_name(name: str) -> str:
    """Strain ismini temizler ve standardize eder"""
    # Gereksiz karakterleri temizle
    name = re.sub(r'[^\w\s\-]', '', name)
    # Fazla boşlukları temizle
    name = " ".join(name.split())
    # Küçük harfe çevir
    return name.lower().strip()

def is_valid_strain_name(name: str) -> bool:
    """Verilen ismin geçerli bir strain ismi olup olmadığını kontrol eder"""
    if not name:
        return False
        
    # Çok kısa veya çok uzun isimleri ele
    if len(name) < 2 or len(name) > 50:
        return False
    
    # Sadece sayı içeren isimleri reddet
    if name.isdigit():
        return False
    
    # Genel kelimeler listesi (bunlar tek başına strain ismi olamaz)
    common_words = {
        "strain", "weed", "cannabis", "marijuana", "pot", "grass",
        "nasıl", "nedir", "hakkında", "türü", "çeşidi", "varyete",
        "esrar", "ot", "kenevir"
    }
    
    # Tek kelimelik strain ise ve genel kelimeler listesinde ise reddet
    if " " not in name and name in common_words:
        return False
    
    return True