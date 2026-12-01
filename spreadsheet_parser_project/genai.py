from google import genai

ai_client = genai.Client()

def vectorization(text_content: str):
    response = ai_client.models.embed_content(
        model="gemini-embedding-004", contents=text_content
    )
    return response.embeddings[0].values

def rag_generation(user_question: str, context: str):
    response = ai_client.models.generate_content(
        model="gemini-pro-2", 
        prompt=f"Context: {context}\n\nUser Question: {user_question}\n\nAnswer:"
    )
    return response.output_text

ai_client.models.generate_content()