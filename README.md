# Asistente SSD — Superintendencia de Servicios Digitales

Asistente conversacional para el portal oficial de la **Superintendencia de Servicios Digitales (SSD)**, encargado de resolver consultas ciudadanas sobre el **Reglamento Interno y Guía de Trámites — Edición Oficial 2026 (Tomo I · N.° 014)**.

El sistema combina una arquitectura **RAG (Retrieval-Augmented Generation)** sobre el PDF oficial del reglamento, **memoria conversacional** para preguntas de seguimiento y una **herramienta de validación normativa** que filtra consultas según las reglas del organismo.

---

## Arquitectura del sistema

![alt text](image.png)

El portal expone una mesa de consulta flotante (chat) en el sitio público de la SSD. El asistente:

1. Recupera fragmentos relevantes del reglamento mediante búsqueda vectorial (FAISS).
2. Aplica una *tool* interna de validación sobre la consulta del ciudadano.
3. Construye un prompt institucional con el historial reciente y responde con el LLM.

---

## Cómo ejecutar el proyecto

### Backend

Ir a la carpeta del servidor:
```bash
cd backend
```

Instalar dependencias:
```bash
pip install fastapi uvicorn python-multipart langchain langchain-community langchain-huggingface langchain-groq sentence-transformers faiss-cpu python-dotenv pypdf
```

Crear archivo `.env`:
```bash
GROQ_API_KEY=tu_api_key_aqui
```

Ejecutar el servidor (expone `http://127.0.0.1:8000`):
```bash
python main.py
```

### Frontend

Ir a la carpeta:
```bash
cd frontend
```

Abrir `index.html` con Live Server o directamente en el navegador. Desde el panel **“Acceso administrativo”** del header, cargar el PDF oficial del reglamento para activar el asistente.

---

## Flujo del sistema

![alt text](image-1.png)

1. El administrador carga el PDF oficial (`POST /upload`).
2. El backend lo divide en *chunks*, genera *embeddings* y construye el índice FAISS en memoria.
3. El ciudadano abre la **Mesa de Consulta** desde el portal y envía su pregunta (`POST /ask`).
4. El sistema recupera los 3 fragmentos más relevantes, ejecuta la *tool* si corresponde, formatea el historial y consulta al LLM.
5. La respuesta se devuelve junto con el contador de historial y los *chunks* utilizados, con la advertencia oficial: *“Las respuestas tienen carácter informativo. No constituyen resolución oficial.”*

---

## Componentes clave

1. **Base de Conocimiento (RAG)**
   - PDF oficial: Reglamento Interno y Guía de Trámites — Edición Oficial 2026.
   - Vector Store en **FAISS** con *chunks* de 700 caracteres y solapamiento de 50.
   - Recuperación por similitud (top-k = 3) para cada consulta.

2. **Tool de validación normativa**
   - Función personalizada que evalúa palabras clave de la consulta para anteponer una **regla técnica** al prompt del LLM.
   - Permite reforzar criterios institucionales (filtros de cumplimiento, advertencias, restricciones) antes de que el modelo genere la respuesta.

3. **Memoria conversacional**
   - Historial manual en memoria del servidor con las últimas 3 interacciones, lo que permite seguimientos del tipo
     *“¿Cuál es el plazo del T-23?”* → *“¿Y cuánto cuesta el arancel?”*
   - El historial se reinicia automáticamente al cargar un nuevo PDF.

4. **Identidad institucional del agente**
   - Prompt de sistema con tono **formal, breve y normativo**, alineado con la identidad visual del portal SSD (paleta navy / burdeos / papel).
   - Respuestas siempre referenciadas al texto vigente.

---

## Stack utilizado

- **Framework IA:** LangChain
- **LLM:** Llama-3.1-8b-instant (vía Groq)
- **Vector Store:** FAISS
- **Embeddings:** HuggingFace (`all-MiniLM-L6-v2`)
- **Backend:** FastAPI (Python)
- **Frontend:** HTML5, Tailwind CSS (CDN) y JavaScript Vanilla
- **Tipografía:** Inter + Source Serif 4 (Google Fonts)

---

## Endpoints

| Método | Ruta      | Descripción                                                       |
| ------ | --------- | ----------------------------------------------------------------- |
| `POST` | `/upload` | Carga el PDF oficial y construye el índice vectorial.             |
| `POST` | `/ask`    | Recibe la consulta del ciudadano y devuelve la respuesta + RAG.   |

---

## Pruebas del sistema

1. **Caso 1: Consulta sobre un trámite**
   - Entrada: *“¿Qué plazo tiene el trámite T-23 de renovación de licencia operativa?”*
   - Salida esperada: *“El trámite T-23 contempla un plazo de 25 días hábiles en modalidad mixta.”*

2. **Caso 2: Consulta normativa con tool de validación**
   - Entrada: *“¿Puedo presentar una denuncia anónima sin documentación?”*
   - Salida esperada: *“[REGLA TÉCNICA: …] Conforme al reglamento vigente, las denuncias deben acompañarse de la documentación mínima indicada en el artículo correspondiente…”*

3. **Caso 3: Memoria conversacional**
   - Entrada 1: *“¿En qué consiste el trámite T-12?”*
   - Entrada 2: *“¿Cuál es su arancel?”*
   - Salida esperada: *“El T-12 (Acreditación de oficial de cumplimiento) aplica arancel según la tabla vigente.”*

4. **Caso 4: Fuera de dominio**
   - Entrada: *“¿Cómo se hace una pizza?”*
   - Salida esperada: *“Soy el asistente de la Superintendencia de Servicios Digitales y solo puedo orientarte sobre el reglamento y los trámites oficiales.”*

---

## Notas

- Las respuestas del asistente tienen **carácter informativo** y no constituyen resolución oficial de la SSD.
- El índice FAISS se mantiene **en memoria**; al reiniciar el backend es necesario volver a cargar el PDF.
- Para producción se recomienda persistir el índice y proteger el endpoint `/upload` con autenticación administrativa.
