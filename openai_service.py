import openai
from config import Config
import json

class OpenAIService:
    def __init__(self):
        openai.api_key = Config.OPENAI_API_KEY
        self.client = openai.AsyncOpenAI(api_key=Config.OPENAI_API_KEY)
        
        # Master List of Intents (Descriptions for AI)
        self.intents_map = {
            "request_human": "User wants to speak to a human operator/manager. Keywords: 'operator', 'agent', 'manager', 'odam', 'insan', 'real person', 'support agent', 'menedjer'.",
            "greeting": "User says hello, hi, start. Keywords: 'salom', 'assalomu alaykum', 'privet', 'start', '/start', 'hi', 'hello'.",
            "funded_account": "Questions about Funded Account rules, prohibited activities (HFT, hedging). Keywords: 'funded', 'haqiqiy hisob', 'real account', 'copytrade', 'nusxalash'.",
            "challenge_info": "Info about Evaluation/Challenge phases, profit targets, max duration. Keywords: 'sinov', 'challenge', 'bosqich', 'faza', 'two step', 'regular', 'standard', 'evolyutsiya'.",
            "kyc_process": "Questions about KYC, identity verification, documents. Keywords: 'pasport', 'id', 'kyc', 'verifikatsiya', 'rossiya', 'fuqaro'.",
            "payout_info": "Questions about Payouts, profit split, refund, withdrawal. Keywords: 'payout', 'to'lov', 'pul yechish', 'pul chiqarsa', 'withdraw', 'refund', 'viza', 'visa', 'mastercard', 'karta'.",
            "rules_info": "General trading rules: Daily Loss, Max Loss, Leverage, News Trading. Keywords: 'qoidalar', 'rules', 'news', 'yangiliklar', 'stop loss', 'sliv', 'plecho', 'yelka', 'lot'.",
            "login_issues": "User cannot login, forgot password, didnt receive email. Keywords: 'login', 'parol', 'kira olmayapman', 'pochtaga kelmadi'.",
            "support_contact": "How to contact support, email, telegram. Keywords: 'admin', 'yordam', 'support', 'aloqa', 'operator'.",
            "company_info": "General info about IFF Fund company, location (Dubai). Keywords: 'kompaniya', 'ofis', 'qayerda'.",
            "cant_login_in_platform": "Technical issues logging into cTrader/MatchTrader. Keywords: 'authorization failed', 'platformaga kira olmayapman'.",
            "cant_pay": "Payment failures, card declined. Keywords: 'to'lov o'tmayapti', 'karta', 'crypto', 'pay'.",
            "ctrader_matchtrader_info": "How to download/install cTrader/MatchTrader. Keywords: 'yuklab olish', 'download', 'ctrader', 'matchtrader', 'ilova'.",
            "mt5_info": "Questions about Metatrader 5 (MT5). It is coming soon. Keywords: 'mt5', 'metatrader 5', 'metatrader', 'mt4'.",
            "info_for_site": "Questions about the website, dashboard. Keywords: 'sayt', 'dashboard', 'kabinet'.",
            "payout_error": "Why was payout rejected? Reasons: KYC missing, rule breach. Keywords: 'payout rad etildi', 'rejected', 'kelmadi'.",
            "platform_error": "Specific platform errors: Connection failed, Market Closed. Keywords: 'xatolik', 'error', 'ishlamayapti'.",
            "site_error": "Website not loading, 404 error. Keywords: 'sayt ochilmayapti', '404'.",
            "vacancy_info": "Questions about jobs, vacancies. Keywords: 'ish', 'vakansiya', 'job', 'work'.",
            "max_drawdown_and_payout": "Detailed explanation of Max Drawdown calculation. Keywords: 'max drawdown', 'zarar', 'statik'."
        }

    async def determine_intent(self, user_message: str, context: list = None):
        """
        Analyzes the message and returns the most likely intent from the list.
        """
        messages = [
            {"role": "system", "content": (
                "You are an intelligent intent classifier for a Prop Trading Firm support bot. "
                "The user will ask questions in **UZBEK, RUSSIAN, or ENGLISH**. "
                "Your job is to identify two things: \n"
                "1. The INTENT_CODE from the list below.\n"
                "2. The LANGUAGE of the user's message ('uz', 'ru', 'en').\n\n"
                "Return the result in this exact format: `INTENT_CODE|LANGUAGE`\n"
                "Example: `payout_info|ru` or `greeting|uz`.\n"
                "If unsure about intent, return `UNKNOWN|lang`.\n\n"
                "List of Intents:\n" + 
                "\n".join([f"- {code}: {desc}" for code, desc in self.intents_map.items()])
            )}
        ]
        
        # Add context if available (last 2-3 messages)
        if context:
            for msg in context:
                messages.append({"role": "user" if msg['is_user'] else "assistant", "content": msg['text']})
        
        messages.append({"role": "user", "content": user_message})

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",  # Using a fast, cost-effective model
                messages=messages,
                temperature=0.0
            )
            
            content = response.choices[0].message.content.strip()
            
            # Format usually "INTENT|LANG", e.g. "payout_info|ru" or "UNKNOWN|uz"
            if "|" in content:
                parts = content.split("|")
                intent = parts[0].strip()
                lang = parts[1].strip().lower()
            else:
                # Fallback if AI forgets format
                intent = content
                lang = 'uz' 

            # Validation
            if intent not in self.intents_map:
                intent = "UNKNOWN"
            if lang not in ['uz', 'ru', 'en']:
                lang = 'uz'
            
            return intent, lang
                
        except Exception as e:
            print(f"OpenAI API Error: {e}")
            return "UNKNOWN", "uz"
