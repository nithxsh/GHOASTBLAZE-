import os
try:
    import chromadb
except ImportError:
    chromadb = None

class RAGMemory:
    def __init__(self, db_path):
        self.db_path = db_path
        self.client = None
        self.collection = None
        self.enabled = True
        
        if chromadb:
            try:
                self.client = chromadb.PersistentClient(path=self.db_path)
                self.collection = self.client.get_or_create_collection(name="ghostblaze_memory")
                print(f"[OpenClaw] RAG Memory initialized at {self.db_path}")
            except Exception as e:
                print(f"[OpenClaw] Failed to init ChromaDB: {e}")
                self.enabled = False
        else:
            print("[OpenClaw] ChromaDB not installed. Persistent memory disabled.")
            self.enabled = False
            
    def store_memory(self, session_id, text, metadata=None):
        if not self.enabled or not self.collection: return
        
        # In a real app we'd hash the text or use a UUID for the ID
        import uuid
        doc_id = str(uuid.uuid4())
        
        if metadata is None:
            metadata = {}
        metadata["session_id"] = session_id
        
        try:
            self.collection.add(
                documents=[text],
                metadatas=[metadata],
                ids=[doc_id]
            )
            print(f"[OpenClaw] Stored vector memory: {doc_id}")
        except Exception as e:
            print(f"[OpenClaw] Error storing memory: {e}")
            
    def retrieve_context(self, query_text, n_results=3):
        if not self.enabled or not self.collection: return ""
        
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results
            )
            
            if not results["documents"] or not results["documents"][0]:
                return ""
                
            context = "\n---\n".join(results["documents"][0])
            return f"\n[RAG Retrieved Context]:\n{context}\n"
        except Exception as e:
            print(f"[OpenClaw] Error retrieving memory: {e}")
            return ""
            
    def wipe_memory(self):
        if not self.enabled or not self.client: return
        try:
            self.client.delete_collection("ghostblaze_memory")
            self.collection = self.client.get_or_create_collection(name="ghostblaze_memory")
            print("[OpenClaw] RAG Memory wiped successfully.")
        except Exception as e:
            print(f"[OpenClaw] Error wiping memory: {e}")
