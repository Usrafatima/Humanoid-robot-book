import os
from langchain_ollama import OllamaLLM as Ollama
from langchain_core.prompts import PromptTemplate
from sentence_transformers import SentenceTransformer
from backend.src.db.vector_db import get_chroma_client, get_or_create_collection
from backend.src.models.user_profile import UserProfile
from typing import Optional

class RAGService:
    def __init__(self, model_name="llama2", embedding_model_name="all-MiniLM-L6-v2", chroma_path=None):
        try:
            self.llm = Ollama(model=model_name)
        except Exception as e:
            print(f"Warning: Could not initialize Ollama with model '{model_name}': {e}")
            print("Please ensure Ollama server is running and the model is downloaded.")
            self.llm = None

        self.embedding_model = SentenceTransformer(embedding_model_name)
        
        if chroma_path is None:
            self.chroma_path = os.path.join(os.getcwd(), 'chroma_data')
        else:
            self.chroma_path = chroma_path
            
        self.chroma_client = get_chroma_client(path=self.chroma_path)
        self.collection = get_or_create_collection(self.chroma_client)

        self.base_prompt_template = """You are an AI assistant for a humanoid robotics textbook. 
            Answer the user's question based ONLY on the provided context. 
            If the answer cannot be found in the context, politely state that you don't know.
            {user_persona}
            {language_instruction}
            
            Context:
            {context}
            
            Question:
            {question}
            
            Answer:"""
        
    def query(self, question: str, user_profile: Optional[UserProfile] = None, language: str = "en", n_results: int = 5) -> str:
        if self.llm is None: # Corrected from self.llm === None
            return "I am sorry, but the LLM is not initialized. Please check the Ollama server and model."

        query_embedding = self.embedding_model.encode(question).tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=['documents', 'metadatas']
        )
        
        retrieved_documents = results['documents'][0] if results['documents'] else []
        retrieved_metadatas = results['metadatas'][0] if results['metadatas'] else []

        if not retrieved_documents:
            return "I couldn't find any relevant information in the textbook to answer your question."

        context_parts = []
        for i, doc in enumerate(retrieved_documents):
            meta = retrieved_metadatas[i]
            context_parts.append(
                f"--- Chapter {meta.get('chapter_number', 'N/A')}: "
                f"{meta.get('title', 'N/A')} - Section: {meta.get('section_title', 'N/A')} ---\n"
                f"{doc}\n"
            )
        
        context = "\n\n".join(context_parts)

        user_persona_str = ""
        if user_profile:
            user_persona_str = (
                f"The user's preferred language is {user_profile.preferred_language}. "
                f"Their reading level is {user_profile.reading_level}. "
                f"Their interests include: {', '.join(user_profile.interests)}. "
                f"Tailor your answer to a {user_profile.reading_level} level, "
                f"and consider their interests."
            )
        
        language_instruction_str = f"Respond in {language}."

        prompt_template = PromptTemplate(
            template=self.base_prompt_template,
            input_variables=["context", "question", "user_persona", "language_instruction"]
        )
        formatted_prompt = prompt_template.format(
            context=context, 
            question=question, 
            user_persona=user_persona_str,
            language_instruction=language_instruction_str
        )
        
        response = self.llm.invoke(formatted_prompt)
        
        return response

if __name__ == "__main__":
    rag_service = RAGService()
    
    beginner_profile = UserProfile(
        username="test_beginner", 
        preferred_language="en", 
        reading_level="beginner", 
        interests=["basic concepts"]
    )
    
    advanced_profile = UserProfile(
        username="test_advanced", 
        preferred_language="en", 
        reading_level="advanced", 
        interests=["kinematics", "control systems"]
    )

    if rag_service.llm:
        print("RAG Service initialized. Asking a question...")
        
        print("\n--- Question for Beginner ---")
        response = rag_service.query("What is a humanoid robot?", user_profile=beginner_profile)
        print(response)
        
        print("\n--- Question for Advanced ---")
        response = rag_service.query("Explain the nuances of bipedal dynamic walking control.", user_profile=advanced_profile)
        print(response)
        
        print("\n--- General Question ---")
        response = rag_service.query("What is the capital of France?")
        print(response)
    else:
        print("RAG Service could not be initialized. Please check your setup.")
