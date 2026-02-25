from src.groq_service import groq_service
from src.cache_manager import cache
from src.fallback_classifier import fallback

class HybridClassifier:
    """3-уровневый классификатор: Кеш → Groq → Fallback"""
    
    async def classify(self, message: str, context: list = None):
        # УРОВЕНЬ 1: КЕШ (< 1 мс)
        cached = cache.get(message)
        if cached:
            print(f"💾 Cache HIT: {message[:30]}")
            # Возвращаем в старом формате + пустой список для совместимости
            return cached['intent'], cached['lang'], cached['confidence'], []
        
        # УРОВЕНЬ 2: ПРОСТЫЕ ПРАВИЛА (< 1 мс)
        msg_lower = message.lower().strip()
        if msg_lower in ['/start', 'start']:
            cache.set(message, 'greeting', 'en', 100)
            return 'greeting', 'en', 100, []
        elif msg_lower in ['привет', 'privet']:
            cache.set(message, 'greeting', 'ru', 100)
            return 'greeting', 'ru', 100, []
        elif msg_lower in ['salom', 'assalomu alaykum']:
            cache.set(message, 'greeting', 'uz', 100)
            return 'greeting', 'uz', 100, []
        
        # УРОВЕНЬ 3: GROQ AI (0.5-1 сек) - теперь возвращает 4 значения!
        try:
            intent, lang, confidence, intents_list = await groq_service.determine_intent(message, context)
            
            # Сохраняем в кеш если уверенность высокая (только первый интент)
            if confidence > 70:
                cache.set(message, intent, lang, confidence)
            
            return intent, lang, confidence, intents_list
            
        except Exception as e:
            print(f"⚠️ Groq failed, using fallback: {e}")
            
            # УРОВЕНЬ 4: FALLBACK (keywords)
            intent, lang, confidence = fallback.classify(message)
            return intent, lang, confidence, []
    
    def get_cache_size(self):
        return cache.size()

classifier = HybridClassifier()
