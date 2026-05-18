from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os
import tempfile
from dotenv import load_dotenv

# --- IMPORTACIONES ---
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq

# Variables de Entorno
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- SISTEMA DE ESTADO ---
system_state = {
    "db": None,
    "chat_history": [] 
}

# --- TOOL DE ANÁLISIS TÉCNICO  ---
def tool_analisis_minimalismo(descripcion: str):
    caos = ["sombras", "degradados", "muchos colores", "complejo", "ia", "robot", "brillos", "3d", "brillante"]
    if any(palabra in descripcion.lower() for palabra in caos):
        return "CRÍTICA: Esta idea rompe el minimalismo. Es visualmente saturada y difícil de reproducir."
    return "ANÁLISIS: Propuesta limpia y viable."

class ChatResponse(BaseModel):
    status: str
    answer: str
    history_count: int
    chunks_recovered: Optional[List[str]] = None

# Inicialización de Embeddings (Modelo ligero)
embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# --- ENDPOINT PARA CARGAR PDF ---
@app.post("/upload")
async def setup_agent(file: UploadFile = File(...)):
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        loader = PyPDFLoader(tmp_path)
        documents = loader.load()
        
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=50)
        chunks = text_splitter.split_documents(documents)

        db = FAISS.from_documents(chunks, embeddings_model)
        system_state["db"] = db
        system_state["chat_history"] = [] # Reset de memoria al cargar nuevo PDF

        os.unlink(tmp_path)
        return {"status": "success", "message": "Agente Pixel & Essence activado y listo."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# --- ENDPOINT DE CHAT (Lógica de Venta e IA) ---
@app.post("/ask", response_model=ChatResponse)
async def chat_with_agent(question: str = Form(...)):
    if system_state["db"] is None:
        return {"status": "error", "answer": "Hola. Antes de empezar, por favor carga mi base de conocimiento en el panel superior.", "history_count": 0}

    try:
        # 1. Recuperar Contexto del PDF (RAG)
        docs = system_state["db"].similarity_search(question, k=3)
        context = "\n".join([doc.page_content for doc in docs])

        # 2. Ejecutar Tool si el usuario propone una idea
        info_tool = ""
        if any(word in question.lower() for word in ["logo", "diseño", "idea", "crear", "hacer"]):
            info_tool = f"\n[REGLA TÉCNICA: {tool_analisis_minimalismo(question)}]\n"

        # 3. Formatear Historial (Memoria Manual)
        history_str = ""
        for h in system_state["chat_history"][-3:]: # Solo los últimos 3 mensajes para agilidad
            history_str += f"Usuario: {h['q']}\nAsistente: {h['a']}\n"

        # 4. Configuración del LLM
        llm = ChatGroq(
            groq_api_key=GROQ_API_KEY,
            model_name="llama-3.1-8b-instant",
            temperature=0.4
        )

        # 5. PROMPT (Vendedor Minimalista)
        system_instruction = f"""
        Eres el asistente de élite de la agencia 'Pixel & Essence'. 
        TU PERSONALIDAD: Elegante, breve, profesional y amante del minimalismo.
        
        TUS REGLAS:
        1. Si el cliente pregunta por logos o servicios en general, NO des precios todavía. 
           Pregunta amablemente: "¿Te interesaría un estilo Minimalista, Elegante o Corporativo?"
        2. Solo cuando el cliente elija un estilo o pregunte directamente por costos, menciona los Packs (Minimal $500 o Pro $1,200).
        3. Siempre defiende el diseño humano y rechaza la IA.
        4. Usa el contexto del PDF para responder dudas técnicas o de ubicación.

        CONTEXTO DEL PDF: {context}
        {info_tool}
        HISTORIAL DE CHARLA: {history_str}
        """

        full_prompt = f"{system_instruction}\nCliente dice: {question}\nRespuesta corta del asistente:"

        # Invocar modelo
        response = llm.invoke(full_prompt)
        answer = response.content

        # 6. Guardar en Memoria
        system_state["chat_history"].append({"q": question, "a": answer})

        return {
            "status": "success",
            "answer": answer,
            "history_count": len(system_state["chat_history"]),
            "chunks_recovered": [doc.page_content for doc in docs]
        }

    except Exception as e:
        return {"status": "error", "answer": f"Error de conexión: {str(e)}", "history_count": 0}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)