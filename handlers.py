from telethon import events, TelegramClient
from datetime import datetime, timedelta
import asyncio
from config import Config
from src.database import db
from src.hybrid_classifier import classifier
from src.semantic_search import get_semantic_search

# Инициализируем semantic search при старте модуля
semantic_search = None

async def register_handlers(client: TelegramClient):
    global semantic_search
    
    # Инициализация semantic search БЕЗ rebuild
    if semantic_search is None:
        semantic_search = get_semantic_search()
        print("✅ Semantic search ready!")
    
    # --- SILENCE MODE TRIGGER (Outgoing Messages) ---
    @client.on(events.NewMessage(outgoing=True))
    async def handle_outgoing(event):
        if event.is_private:
            user_id = event.chat_id
            until_time = datetime.now() + timedelta(minutes=Config.SILENCE_DURATION)
            await db.set_manual_mode(user_id, until_time)
            print(f"[Silence Mode] Enabled for {user_id} until {until_time}")

    # --- INCOMING MESSAGES HANDLER ---
    @client.on(events.NewMessage(incoming=True))
    async def handle_incoming(event):
        print(f"📥 Received message from {event.sender_id}")
        
        if not event.is_private:
            print(f"  ⏭️ Skipped (not private chat)")
            return 

        sender_id = event.sender_id
        user_text = event.raw_text
        print(f"  📝 Text: {user_text[:80]}")
        
        # 1. Check Silence Mode (skip for Admin)
        if sender_id != Config.ADMIN_ID:
            manual_mode_until = await db.get_manual_mode(sender_id)
            if manual_mode_until:
                try:
                    if isinstance(manual_mode_until, str):
                        until_dt = datetime.fromisoformat(manual_mode_until)
                    else:
                        until_dt = manual_mode_until
                    
                    if datetime.now() < until_dt:
                        print(f"  🔇 [Silence] Ignoring until {until_dt}")
                        return
                except Exception as e:
                    print(f"  ⚠️ Error checking silence: {e}")

        # 2. Get History (for context)
        history = await db.get_conversation_history(sender_id, limit=3)
        
        # 3. CLASSIFY via Hybrid System
        print(f"  🔍 Classifying...")
        intent_code, lang, confidence, intents_list = await classifier.classify(user_text, history)
        
        print(f"  ✅ Intent: {intent_code} | Lang: {lang} | Confidence: {confidence}%")
        
        # 4. SEMANTIC SEARCH
        response_text = None
        
        if confidence >= 0.7 and intent_code != 'UNKNOWN':
            print(f"  🔎 Searching in knowledge base...")
            matches = await semantic_search.search(user_text, lang=lang, top_k=3)
            
            if matches and matches[0]['similarity'] >= 70:
                best_match = matches[0]
                response_text = best_match['answer']
                print(f"  📚 Found! Similarity: {best_match['similarity']:.1f}%")
                print(f"  📖 Matched: {best_match['question'][:60]}")
            else:
                # Fallback: старый метод
                response_text = await db.get_response(intent_code, lang)
                if response_text:
                    print(f"  📝 Using intent-based response")
        
        # 5. Handle multi-intent
        if len(intents_list) > 1:
            print(f"  📌 Multi-intent ({len(intents_list)} questions)")
            multi_responses = []
            for idx, intent_data in enumerate(intents_list[:3], 1):
                matches = await semantic_search.search(
                    user_text, 
                    lang=intent_data['lang'], 
                    top_k=1
                )
                if matches and matches[0]['similarity'] >= 60:
                    multi_responses.append(f"📌 Вопрос {idx}:\n\n{matches[0]['answer']}")
            
            if multi_responses:
                response_text = "\n\n".join(multi_responses)
        
        # 6. If no answer → request human
        if not response_text or intent_code == 'UNKNOWN' or confidence < 0.7:
            print(f"  🆘 No answer found, requesting human")
            intent_code = 'request_human'
            response_text = await db.get_response('request_human', lang)
            
            if not response_text:
                response_text = {
                    'uz': "Kechirasiz, tushunmadim. Operator siz bilan tez orada bog'lanadi.",
                    'ru': "Извините, не понял. Оператор свяжется с вами в ближайшее время.",
                    'en': "Sorry, I didn't understand. An operator will contact you soon."
                }.get(lang, "Sorry, I didn't understand.")
            
            # Notify admin
            try:
                user_info = await event.get_sender()
                username = user_info.username or user_info.first_name or str(sender_id)
                admin_msg = f"🆘 NEED HUMAN\n\nUser: @{username} ({sender_id})\nMessage: {user_text}"
                await client.send_message(Config.ADMIN_ID, admin_msg)
            except Exception as e:
                print(f"  ⚠️ Error notifying admin: {e}")
        
        # 7. Send response
        try:
            await event.respond(response_text)
            print(f"  💬 Sent: {response_text[:100]}")
        except Exception as e:
            print(f"  ❌ Error sending: {e}")
        
        # 8. Save to conversation history
        await db.save_conversation_turn(sender_id, 'user', user_text, intent_code)
        await db.save_conversation_turn(sender_id, 'assistant', response_text, intent_code)
        
        # 9. Log message
        await db.log_message(sender_id, user_text, intent_code, lang, response_text)
        print(f"  ✅ Done!")

    print("✅ Handlers registered successfully (Semantic Search + Groq)")
