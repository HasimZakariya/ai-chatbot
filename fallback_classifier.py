class FallbackClassifier:
    """Резервный классификатор (keywords)"""
    
    KEYWORDS = {
        'greeting': ['привет', 'hi', 'hello', 'salom', 'start', 'assalomu'],
        'payout_info': ['payout', 'выплата', 'to\'lov', 'withdraw', 'pul yechish', 'visa', 'mastercard'],
        'request_human': ['operator', 'оператор', 'human', 'agent', 'manager', 'odam'],
        'login_issues': ['login', 'parol', 'password', 'kirish', 'войти'],
        'cant_pay': ['pay', 'оплата', 'karta', 'card', 'payment', 'to\'lov', 'crypto'],
        'challenge_info': ['challenge', 'sinov', 'evaluation', 'bosqich', 'фаза'],
        'platform_error': ['error', 'ошибка', 'xatolik', 'failed', 'не работает', 'ishlamayapti'],
        'rules_info': ['rules', 'qoidalar', 'правила', 'qoida', 'loss', 'zarar'],
    }
    
    def classify(self, text: str):
        """Простая классификация по ключевым словам"""
        text_lower = text.lower()
        
        # Определяем язык
        lang = self._detect_lang(text_lower)
        
        # Поиск по keywords
        for intent, keywords in self.KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    print(f"🔍 Fallback: {intent} (keyword: {kw})")
                    return intent, lang, 70
        
        return 'UNKNOWN', lang, 0
    
    def _detect_lang(self, text: str):
        """Простое определение языка"""
        ru_words = ['привет', 'как', 'что', 'и', 'в', 'на']
        en_words = ['hello', 'how', 'what', 'the', 'is']
        
        if any(w in text for w in ru_words):
            return 'ru'
        elif any(w in text for w in en_words):
            return 'en'
        return 'uz'

fallback = FallbackClassifier()
