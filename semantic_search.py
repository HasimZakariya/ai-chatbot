import chromadb
import os

class SemanticSearchService:
    """Векторный поиск по базе знаний через ChromaDB"""
    
    def __init__(self, db_path="./chroma_db"):
        """Инициализация ChromaDB (новая версия)"""
        # Новый формат: PersistentClient вместо Client(Settings(...))
        self.client = chromadb.PersistentClient(path=db_path)
        
        # Создаём или получаем коллекцию
        try:
            self.collection = self.client.get_collection("knowledge_base")
            print(f"✅ Loaded existing knowledge base ({self.collection.count()} items)")
        except:
            self.collection = self.client.create_collection(
                name="knowledge_base",
                metadata={"hnsw:space": "cosine"}  # Косинусное сходство
            )
            print("📦 Created new knowledge base collection")
    
    async def add_knowledge(self, intent: str, lang: str, question: str, answer: str, kb_id: int):
        """Добавляет вопрос в векторную базу"""
        doc_id = f"{intent}_{lang}_{kb_id}"
        
        self.collection.add(
            documents=[question],
            metadatas=[{
                "intent": intent,
                "lang": lang,
                "answer": answer,
                "kb_id": kb_id
            }],
            ids=[doc_id]
        )
        print(f"➕ Added: {intent} ({lang}) - {question[:50]}")
    
    async def search(self, query: str, lang: str = None, top_k: int = 3):
        """Ищет похожие вопросы в базе знаний"""
        
        # Формируем фильтр по языку (если указан)
        where_filter = {"lang": lang} if lang else None
        
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where_filter
        )
        
        if not results['documents'] or not results['documents'][0]:
            return []
        
        # Парсим результаты
        matches = []
        for i, doc in enumerate(results['documents'][0]):
            metadata = results['metadatas'][0][i]
            distance = results['distances'][0][i] if 'distances' in results else None
            
            # ChromaDB возвращает distance (меньше = лучше)
            # Преобразуем в similarity (0-100%, больше = лучше)
            similarity = (1 - distance) * 100 if distance is not None else 0
            
            matches.append({
                'question': doc,
                'answer': metadata['answer'],
                'intent': metadata['intent'],
                'lang': metadata['lang'],
                'similarity': similarity,
                'kb_id': metadata['kb_id']
            })
        
        return matches
    
    async def rebuild_from_db(self, db_manager):
        """Перестраивает векторную базу из SQLite"""
        print("🔄 Rebuilding semantic search from database...")
        
        # Очищаем старую коллекцию
        try:
            self.client.delete_collection("knowledge_base")
        except:
            pass
        
        self.collection = self.client.create_collection(
            name="knowledge_base",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Загружаем все записи из БД
        import aiosqlite
        async with aiosqlite.connect(db_manager.db_path) as db:
            cursor = await db.execute("""
                SELECT id, intent, language, question, answer 
                FROM knowledge_base
            """)
            rows = await cursor.fetchall()
            
            batch_docs = []
            batch_metas = []
            batch_ids = []
            
            for row in rows:
                kb_id, intent, lang, question, answer = row
                
                doc_id = f"{intent}_{lang}_{kb_id}"
                batch_ids.append(doc_id)
                batch_docs.append(question)
                batch_metas.append({
                    "intent": intent,
                    "lang": lang,
                    "answer": answer,
                    "kb_id": kb_id
                })
            
            # Добавляем всё батчем
            if batch_docs:
                self.collection.add(
                    documents=batch_docs,
                    metadatas=batch_metas,
                    ids=batch_ids
                )
                print(f"✅ Loaded {len(batch_docs)} knowledge items into vector DB")
            else:
                print("⚠️ No knowledge items found in database")
    
    def get_stats(self):
        """Статистика векторной базы"""
        count = self.collection.count()
        return {
            'total_items': count,
            'collection_name': self.collection.name
        }


# Singleton instance
semantic_search = None

def get_semantic_search():
    """Ленивая инициализация"""
    global semantic_search
    if semantic_search is None:
        semantic_search = SemanticSearchService()
    return semantic_search
