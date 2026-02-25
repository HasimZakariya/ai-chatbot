from groq import AsyncGroq
import os
from dotenv import load_dotenv
load_dotenv()


GROQ_SYSTEM_PROMPT = """You are IFF Fund support classifier.

MULTI-INTENT SUPPORT: If message contains MULTIPLE questions, return ALL intents separated by semicolon (;)

FORMAT:
- Single intent: INTENT|LANG|SCORE
- Multiple intents: INTENT1|LANG|SCORE; INTENT2|LANG|SCORE

EXAMPLES:
"Не могу вывести деньги" -> payout_error|ru|95
"Как вывести деньги и когда приходит payout" -> payout_info|ru|90; withdrawal_time|ru|85
"Привет, хочу узнать про KYC" -> greeting|ru|95; kyc_process|ru|85

🎯 AVAILABLE INTENTS (30 total):

1. greeting — Приветствие (Hello, Salom, Привет)
2. what_is_iff — Что такое IFF Fund?
3. how_to_start — Как начать?
4. challenge_info — Что такое Challenge? (Sinov bosqichi)
5. cant_login_in_platform — Не могу войти (Login issues, kira olmayapman)
6. password_reset — Забыл пароль (Forgot password, Parolni unutdim)
7. payout_info — Как получить выплату? (Mukofotni olish, withdrawal process)
8. withdrawal_time — Сроки вывода (Pul qachon keladi, When money comes)
9. payout_error — Ошибка при выводе (Вывод не работает, Can't withdraw)
10. kyc_process — Что такое KYC? (KYC verification)
11. payment_methods — Способы оплаты (Visa, Humo, Uzcard, crypto)
12. cant_pay — Не могу оплатить Challenge (Payment failed when BUYING)
13. rules_info — Правила торговли (Trading rules, Qoidalar)
14. daily_loss_limit — Дневной лимит потерь (Kunlik zarar)
15. total_loss_limit — Общий лимит (Umumiy zarar, drawdown)
16. profit_split — Процент прибыли (Foyda ulushi, profit share)
17. contact_support — Как связаться? (Support, yordam)
18. news_trading — Торговля при новостях (News trading)
19. hedging_allowed — Можно хеджировать? (Hedging)
20. allowed_instruments — Разрешенные инструменты (Forex, crypto, indices)
21. leverage_info — Кредитное плечо (Kredit yelkasi, leverage)
22. supported_platforms — Какие платформы? (CTrader, MatchTrader)
23. refund_policy — Возврат средств (Refund, qaytarish)
24. minimum_trading_days — Минимум дней торговли (5 kun)
25. account_monitoring — Где отслеживать аккаунт? (Dashboard)
26. expert_advisors — Можно ботов/EA? (Expert Advisors)
27. weekend_positions — Позиции на выходных
28. is_real_money — Это реальные деньги? (Virtual money)
29. profile_edit — Изменить данные профиля
30. trading_hours — Часы торговли (24/5, 24/7)

⚠️ KEY DISTINCTIONS:
- cant_pay = BUYING challenge (payment when purchasing account)
- payout_error = WITHDRAWING profit (can't get money OUT)
- payout_info = HOW to withdraw (general withdrawal question)
- cant_login_in_platform = login/password issues

WITHDRAWAL KEYWORDS: вывод, вывести, выплата, withdraw, payout, withdrawal, chiqarish, mukofot
PAYMENT KEYWORDS (buying): оплата, купить, buy, payment, to'lov, sotib olish
LOGIN KEYWORDS: войти, логин, пароль, login, password, kirish, parol

If UNKNOWN intent -> UNKNOWN|LANG|0

USER MESSAGE:"""


class GroqService:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set in .env")
        self.client = AsyncGroq(api_key=api_key)
        self.model = "llama-3.1-8b-instant"

    async def determine_intent(self, user_message: str, context: list = None):
        """
        Определяет интент сообщения пользователя через Groq AI
        Возвращает: (intent, lang, confidence, intents_list)
        """
        # Готовим промпт
        full_prompt = GROQ_SYSTEM_PROMPT + f"\n\n{user_message}"
        
        # Добавляем контекст если есть
        if context:
            context_str = "\n".join([f"- {msg}" for msg in context[-3:]])  # последние 3 сообщения
            full_prompt = f"CONTEXT:\n{context_str}\n\n" + full_prompt
        
        try:
            # Запрос к Groq
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": full_prompt}],
                temperature=0.3,
                max_tokens=100
            )
            
            result = response.choices[0].message.content.strip()
            
            # Парсим ответ
            # Формат: INTENT|LANG|SCORE или INTENT1|LANG|SCORE; INTENT2|LANG|SCORE
            intents_list = []
            
            if ';' in result:
                # Multi-intent
                parts = result.split(';')
                for part in parts:
                    intent, lang, score = part.strip().split('|')
                    intents_list.append({
                        "intent": intent.strip(),
                        "lang": lang.strip(),
                        "confidence": int(score.strip())
                    })
                
                # Возвращаем первый (самый релевантный)
                primary = intents_list[0]
                return (
                    primary['intent'],
                    primary['lang'],
                    primary['confidence'] / 100.0,
                    intents_list
                )
            else:
                # Single intent
                intent, lang, score = result.split('|')
                return (
                    intent.strip(),
                    lang.strip(),
                    int(score.strip()) / 100.0,
                    [{"intent": intent.strip(), "lang": lang.strip(), "confidence": int(score.strip())}]
                )
        
        except Exception as e:
            print(f"❌ Groq error: {e}")
            return ("UNKNOWN", "en", 0.0, [])


groq_service = GroqService()
