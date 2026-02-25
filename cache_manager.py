from datetime import datetime, timedelta

class SimpleCache:
    """Простой in-memory кеш"""
    
    def __init__(self):
        self.cache = {}
    
    def get(self, message: str):
        key = self._hash(message)
        
        if key in self.cache:
            data = self.cache[key]
            
            # Проверяем TTL (1 час)
            if datetime.now() < data['expires']:
                return data
            else:
                del self.cache[key]
        
        return None
    
    def set(self, message: str, intent: str, lang: str, confidence: int):
        key = self._hash(message)
        
        self.cache[key] = {
            'intent': intent,
            'lang': lang,
            'confidence': confidence,
            'expires': datetime.now() + timedelta(hours=1)
        }
    
    def _hash(self, text: str):
        return hash(text.lower().strip())
    
    def size(self):
        return len(self.cache)
    
    def clear_expired(self):
        """Очистка устаревших"""
        now = datetime.now()
        expired = [k for k, v in self.cache.items() if now > v['expires']]
        
        for key in expired:
            del self.cache[key]
        
        return len(expired)

cache = SimpleCache()
