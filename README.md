# SunoAI

**SunoAI** is a YouTube podcast and long-form video intelligence assistant. It turns a YouTube video's available transcript into searchable context, allowing users to ask questions and receive answers grounded in the discussion, with links to the relevant moments in the video.

The application is built as a split frontend/backend system:
- **Frontend:** Next.js 16, React and TypeScript, hosted on Vercel.
- **Backend:** FastAPI and Python, hosted on Render.
- **Authentication and data:** Supabase Auth, PostgreSQL and pgvector.
- **Embeddings and retrieval:** `intfloat/multilingual-e5-small`, vector search, keyword search and reranking.
- **Answer generation:** Groq API using the configured chat model.

---

## Contents

1. [What SunoAI does](#what-sunoai-does)
2. [Main features](#main-features)
3. [Architecture](#architecture)
4. [Repository structure](#repository-structure)
5. [Backend: file-by-file guide](#backend-file-by-file-guide)
6. [Frontend: file-by-file guide](#frontend-file-by-file-guide)
7. [Request and ingestion workflows](#request-and-ingestion-workflows)
8. [Technology stack](#technology-stack)
9. [Environment configuration](#environment-configuration)
10. [Local development setup](#local-development-setup)
11. [Database overview](#database-overview)
12. [Deployment](#deployment)
13. [Security notes](#security-notes)

---

## What SunoAI does

A user submits a YouTube URL. The backend extracts the available transcript, cleans it, divides it into overlapping chunks, generates multilingual embeddings and stores those chunks in Supabase. Once ingestion is complete, the user can create a conversation and ask questions about the video.

For each question, SunoAI retrieves relevant transcript passages, expands the context around selected passages, reranks the candidates and sends the resulting context to the LLM. The answer is generated in the conversation's selected response language and includes references to relevant video moments.

SunoAI keeps the transcript in its original language during ingestion. The response language is a conversation-level preference, so it can differ from the transcript language.

## Main features

- YouTube transcript extraction and preprocessing.
- Token-aware transcript chunking with overlap.
- Multilingual passage embeddings using `intfloat/multilingual-e5-small`.
- Semantic retrieval using Supabase pgvector.
- Keyword retrieval and Reciprocal Rank Fusion (RRF).
- Candidate reranking using `BAAI/bge-reranker-v2-m3`.
- Transcript-grounded question answering through Groq.
- Conversation history stored in Supabase.
- Source references displayed as clickable YouTube timestamps.
- Conversation titles, manual renaming and inactivity-based expiry support.
- Asynchronous ingestion through FastAPI background tasks in the current implementation.

---

## Architecture

```text
                         USER
                          |
                          v
              Next.js Frontend (Vercel)
              - Signup / Login
              - Dashboard
              - Video submission
              - Chat interface
                          |
                 HTTPS + Supabase JWT
                          |
                          v
                FastAPI Backend (Render)
                 /                \
                /                  \
       Video Ingestion          Chat / RAG
              |                     |
              v                     v
       YouTube Transcript      Query Embedding
              |                     |
       Transcript Cleaning           v
              |              Hybrid Retrieval
       Token-aware Chunking    /            \
              |          pgvector         Keyword
       Passage Embeddings       \            /
              |                   RRF
              v                    |
       Supabase Storage            v
       - videos              Reranking
       - transcript_chunks         |
                                  v
                         Context Expansion
                                  |
                                  v
                            Groq LLM
                                  |
                                  v
                         Answer + Sources
                                  |
                                  v
                         Next.js Chat UI

       Supabase also provides Authentication,
       PostgreSQL storage and pgvector search.
```

### Main architectural responsibilities

| Layer | Responsibility |
|---|---|
| Next.js frontend | User interface, authentication flows, dashboard and chat experience. |
| FastAPI backend | API endpoints, access validation, ingestion orchestration and RAG workflow. |
| Supabase Auth | User identity and access tokens. |
| Supabase PostgreSQL | Videos, transcript chunks, conversations and messages. |
| pgvector | Semantic similarity search over transcript embeddings. |
| Hugging Face models | Local embedding and reranking inference in the backend process. |
| Groq | LLM inference for transcript-grounded responses. |
| YouTube Transcript API | Retrieval of available captions/transcript segments. |

---

## Repository structure

The following tree documents the project paths established during development. Some folders may contain additional local files as development continues; this guide describes the known application files and their responsibilities.

```text
SunoAI/
|
|-- backend/
|   |-- app/
|   |   |-- main.py
|   |   |-- api/
|   |   |   |-- router.py
|   |   |   `-- v1/
|   |   |       |-- auth.py
|   |   |       |-- chat.py
|   |   |       |-- conversations.py
|   |   |       |-- tts.py
|   |   |       `-- videos.py
|   |   |-- core/
|   |   |   |-- config.py
|   |   |   `-- security.py
|   |   |-- database/
|   |   |   |-- connection.py
|   |   |   `-- repository.py
|   |   |-- schemas/
|   |   |   |-- auth.py
|   |   |   |-- chat.py
|   |   |   |-- conversation.py
|   |   |   |-- tts.py
|   |   |   |-- video.py
|   |   |-- services/
|   |   |   |-- chat_service.py
|   |   |   |-- chunking_service.py
|   |   |   |-- context_service.py
|   |   |   |-- conversation_service.py
|   |   |   |-- embedding_service.py
|   |   |   |-- llm_service.py
|   |   |   |-- reranker_service.py
|   |   |   |-- retrieval_service.py
|   |   |   |-- transcript_cleaner.py
|   |   |   |-- transcript_service.py
|   |   |   `-- tts_service.py
|   |   `-- workers/
|   |       |-- ingestion_worker.py
|   |       `-- video_ingestion.py
|   |-- requirements.txt
|   `-- .env                         # Local secrets; never commit
|
|-- frontend/
|   |-- src/
|   |   |-- app/
|   |   |   |-- layout.tsx
|   |   |   |-- page.tsx
|   |   |   |-- login/
|   |   |   |   `-- page.tsx
|   |   |   |-- signup/
|   |   |   |   `-- page.tsx
|   |   |   |-- dashboard/
|   |   |   |   `-- page.tsx
|   |   |   `-- chat/
|   |   |       `-- [conversationId]/
|   |   |           |-- page.tsx
|   |   |           `-- chat-client.tsx
|   |   |-- components/
|   |   |   `-- auth-form.tsx
|   |   `-- lib/
|   |       |-- api.ts
|   |       |-- auth.ts
|   |       `-- supabase/
|   |           |-- client.ts
|   |           `-- server.ts
|   |-- package.json
|   `-- ...                            # Next.js configuration and lockfiles
|
`-- .gitignore
```

---

## Backend: file-by-file guide

The backend lives in `backend/` and follows a modular FastAPI structure. API route files handle HTTP requests, service files contain application logic, schemas validate request/response data, and database modules communicate with Supabase.

### Application entry point

#### `backend/app/main.py`
- Creates the FastAPI application instance.
- Registers the API router that exposes the versioned application endpoints.
- Configures Cross-Origin Resource Sharing (CORS) so the deployed frontend can call the backend.
- Provides the application-level entry point used by Uvicorn.
- This is the module referenced by the deployment command `uvicorn app.main:app`.

### API routing

#### `backend/app/api/router.py`
- Creates the central API router for the backend.
- Includes the version-one route modules, such as authentication, videos, conversations and chat.
- Keeps endpoint registration separate from the application entry point.
- Provides a single place to add or remove API route groups.
- Helps keep the API organized as the application grows.

#### `backend/app/api/v1/auth.py`
- Contains the versioned authentication-related API routes.
- Provides the backend-facing authentication interface where required by the application.
- Works with the authentication and security utilities rather than implementing database logic itself.
- Keeps authentication endpoints separate from video ingestion and chat endpoints.
- The exact active endpoint behavior is defined by the route implementation in this file.

#### `backend/app/api/v1/videos.py`
- Exposes endpoints related to YouTube video submission, transcript preview and ingestion status.
- Validates the incoming YouTube URL and identifies the video.
- Checks whether the current user already has a matching video record to avoid unnecessary duplicate ingestion.
- Starts transcript processing through FastAPI background tasks and returns an ingestion status to the client.
- Provides status information so the frontend can determine when a video is ready for chat.

#### `backend/app/api/v1/conversations.py`
- Exposes conversation creation, listing, detail retrieval, renaming and deletion endpoints.
- Uses the authenticated user's identity when accessing conversation records.
- Delegates conversation and message operations to the conversation service.
- Returns conversation metadata and stored messages to the frontend.
- Ensures a conversation is checked for ownership before its details are accessed.

#### `backend/app/api/v1/chat.py`
- Defines the endpoint that receives a user's chat question.
- Uses the authenticated-user dependency to identify the caller.
- Validates the chat request through the corresponding Pydantic schema.
- Delegates retrieval, context construction, LLM generation and message persistence to `chat_service.py`.
- Returns the generated answer and its source metadata to the frontend.

#### `backend/app/api/v1/tts.py`
- Holds the API route layer intended for text-to-speech functionality.
- Keeps speech-related HTTP handling separate from the main chat endpoint.
- Works with the TTS schema and service modules when that functionality is enabled.
- TTS is not part of the essential transcript-ingestion and question-answering path.
- Include this route in the central router only when the feature is ready to be exposed.

### Core configuration and security

#### `backend/app/core/config.py`
- Defines application settings using Pydantic Settings.
- Loads configuration values from the backend environment file during local development.
- Holds settings such as the Supabase URL, Supabase secret key and Groq API configuration.
- Centralizes environment-specific configuration instead of scattering secrets and constants across modules.
- Production values should be configured in Render environment variables, not committed to Git.

#### `backend/app/core/security.py`
- Implements the backend dependency used to authenticate incoming API requests.
- Reads the bearer token supplied by the frontend.
- Validates the token through Supabase Auth and obtains the authenticated user's identity.
- Makes the user identity available to protected API endpoints.
- Endpoints must still enforce record ownership when using a privileged Supabase service-role client.

### Database access

#### `backend/app/database/connection.py`
- Creates and provides the Supabase client used by backend modules.
- Reads connection credentials from the centralized application settings.
- Keeps client construction in one reusable location.
- Avoids repeating Supabase initialization in every route or service.
- The backend secret/service-role credential must remain server-side and must never be exposed to the browser.

#### `backend/app/database/repository.py`
- Contains reusable database operations for application records.
- Handles video record creation and status updates.
- Inserts transcript chunks and their generated embeddings into Supabase.
- Provides functions to retrieve video records and stored transcript chunks.
- Keeps low-level database operations separate from transcript processing and chat orchestration.

### Request and response schemas

#### `backend/app/schemas/auth.py`
- Defines Pydantic models for authentication-related request or response data.
- Documents the expected shape of authentication payloads used by the API.
- Allows FastAPI to validate incoming data and generate API documentation.
- Keeps authentication data contracts separate from service implementation.
- Update this schema when the authentication API contract changes.

#### `backend/app/schemas/video.py`
- Defines request and response models for video and transcript operations.
- Represents transcript segments, available transcript languages and chunk preview data.
- Defines the payloads used when starting ingestion and checking video status.
- Keeps the API contract consistent between the video routes and frontend.
- Models ingestion states such as pending, extracting, chunking, embedding, ready and failed.

#### `backend/app/schemas/chat.py`
- Defines the request model for sending a question to a conversation.
- Validates fields such as the conversation identifier and question text.
- Defines the response structure returned by the chat endpoint.
- Keeps chat API validation separate from the retrieval and LLM implementation.
- Provides a clear contract for the frontend chat client.

#### `backend/app/schemas/conversation.py`
- Defines the data contracts for creating and returning conversations.
- Represents conversation metadata such as video association, title and response language.
- Defines message and conversation-detail response structures.
- Includes the request model used when manually renaming a conversation.
- Helps keep conversation endpoints consistent and predictable.

#### `backend/app/schemas/tts.py`
- Defines request and response data structures for text-to-speech operations.
- Keeps speech-generation payload validation separate from chat schemas.
- Provides a stable contract for a future or enabled TTS API route.
- Allows the TTS service to evolve without changing the main chat request format.
- TTS remains an optional capability rather than a dependency of core RAG.

### Application services

#### `backend/app/services/transcript_service.py`
- Retrieves available transcript or caption segments for a YouTube video.
- Uses the YouTube transcript extraction integration.
- Supplies timestamped transcript segments to the ingestion pipeline.
- Preserves the source transcript language rather than translating the transcript during ingestion.
- Provides the raw transcript input for cleaning and chunking.

#### `backend/app/services/transcript_cleaner.py`
- Cleans transcript segments before they are stored or embedded.
- Normalizes transcript text and removes unwanted transcript artifacts where appropriate.
- Retains useful segment timing information for later source attribution.
- Produces cleaner text for the chunking and embedding stages.
- Keeps transcript normalization independent from YouTube retrieval.

#### `backend/app/services/chunking_service.py`
- Splits cleaned transcript segments into token-aware chunks.
- Uses the tokenizer associated with `intfloat/multilingual-e5-small` to measure model input length.
- Applies chunk overlap so adjacent chunks retain some shared context.
- Accounts for the embedding model's input-token limit and its `passage:` prefix.
- Returns chunk text, timestamps, language and token-related metadata for storage.

#### `backend/app/services/embedding_service.py`
- Loads and uses the multilingual E5 embedding model.
- Generates passage embeddings for transcript chunks and query embeddings for user questions.
- Applies the appropriate E5 input prefixes for passage and query inputs.
- Produces 384-dimensional vectors compatible with the configured Supabase pgvector column.
- Keeps model loading and embedding operations centralized for reuse by ingestion and retrieval.

#### `backend/app/services/retrieval_service.py`
- Retrieves candidate transcript chunks relevant to a user's question.
- Combines semantic vector-search results with keyword-search results.
- Uses Reciprocal Rank Fusion (RRF) to combine rankings from the retrieval methods.
- Passes the candidate set to the reranking service and returns the strongest matches.
- Forms the retrieval stage of the RAG pipeline before context construction.

#### `backend/app/services/reranker_service.py`
- Loads the `BAAI/bge-reranker-v2-m3` cross-encoder reranking model.
- Scores query-and-passage pairs to estimate their relevance to the user's question.
- Reorders retrieved candidates using the model's relevance scores.
- Returns the highest-ranked chunks for the downstream context stage.
- The current implementation uses CPU inference, which should be considered when selecting backend memory and compute resources.

#### `backend/app/services/context_service.py`
- Prepares retrieved transcript chunks for the LLM prompt.
- Expands selected chunks with neighboring transcript chunks to restore surrounding discussion.
- Formats timestamps and assigns source labels used for answer citations.
- Builds YouTube timestamp links from the original video identifier and chunk timing.
- Limits the assembled context so the prompt stays within a controlled size.

#### `backend/app/services/llm_service.py`
- Creates the Groq chat-model client using backend configuration.
- Defines the system instructions for transcript-grounded question answering.
- Sends the question and assembled transcript context to the configured LLM.
- Instructs the model to answer in the conversation's selected response language and cite supplied sources.
- Returns the generated answer and model-related information to the chat orchestration layer.

#### `backend/app/services/chat_service.py`
- Orchestrates the complete question-answering workflow for a conversation.
- Verifies conversation and associated video access for the authenticated user.
- Calls retrieval, expands context, assembles source metadata and invokes the LLM.
- Validates cited source labels and persists the user question and assistant answer.
- Returns the answer, messages, sources and model metadata required by the frontend.

#### `backend/app/services/conversation_service.py`
- Implements the business logic for creating and managing conversations.
- Retrieves conversations and messages while checking the user's ownership.
- Creates conversation records associated with an ingested video and response language.
- Supports conversation listing, message retrieval and manual title updates.
- Refreshes the inactivity-based expiry window when a new conversation message is saved.

#### `backend/app/services/tts_service.py`
- Contains the service layer reserved for text-to-speech generation.
- Keeps speech generation separate from LLM answer generation and transcript retrieval.
- Can be connected to a speech provider without changing the core RAG pipeline.
- Is optional for the initial deployment if TTS is not enabled.
- Configure provider credentials server-side if this feature is activated.

### Background processing

#### `backend/app/workers/video_ingestion.py`
- Implements the main video-ingestion pipeline.
- Updates the video's processing status as it moves through extraction, chunking and embedding.
- Calls transcript extraction, cleaning, chunking and passage-embedding services.
- Stores the resulting chunks and embeddings in Supabase before marking the video ready.
- Records a failed status and error information when ingestion cannot be completed.

#### `backend/app/workers/ingestion_worker.py`
- Provides a separate location for background-worker functionality.
- The current ingestion flow invokes `video_ingestion.py` through FastAPI background tasks.
- This file is not required by the current request path unless a separate worker is implemented.
- It can later host a dedicated queue consumer if ingestion is moved out of the web process.
- A dedicated worker would improve isolation for long-running jobs in a production architecture.

### Backend dependency file

#### `backend/requirements.txt`
- Lists the Python packages required by the FastAPI backend.
- Includes the API server, configuration, Supabase and Groq integrations.
- Includes the machine-learning libraries used for embeddings and reranking.
- Is used by local development and the Render build process to install dependencies.
- Keep this file aligned with the imports and Python version used by the backend.

---

## Frontend: file-by-file guide

The frontend lives in `frontend/` and uses Next.js App Router with TypeScript. It is responsible for the user experience and communicates with the FastAPI backend over HTTP.

### App Router pages

#### `frontend/src/app/layout.tsx`
- Defines the root layout shared by all frontend routes.
- Provides the common HTML document structure and global application shell.
- Loads global styles and shared metadata or providers configured for the application.
- Wraps page content so the same top-level setup is applied consistently.
- Acts as the parent layout for login, signup, dashboard and chat pages.

#### `frontend/src/app/page.tsx`
- Implements the root route of the Next.js application.
- Acts as the entry page when a user visits the frontend's base URL.
- Provides the initial landing or redirect behavior configured for the application.
- Keeps the root URL separate from authenticated dashboard and conversation routes.
- Can be updated independently without changing the backend API.

#### `frontend/src/app/login/page.tsx`
- Renders the login page.
- Uses the shared authentication form component for the login experience.
- Connects the page to the frontend authentication utilities.
- Provides the entry point for existing users to authenticate.
- Redirect behavior after successful login is handled by the authentication flow.

#### `frontend/src/app/signup/page.tsx`
- Renders the account-registration page.
- Reuses the shared authentication form component where applicable.
- Connects new-user registration to Supabase Auth through the frontend auth utilities.
- Keeps registration UI separate from the login page.
- Provides the account creation entry point for new SunoAI users.

#### `frontend/src/app/dashboard/page.tsx`
- Implements the authenticated dashboard.
- Provides the main workspace for a user's videos and conversations.
- Connects to backend APIs to submit videos and retrieve relevant application data.
- Acts as the navigation point from video ingestion to a conversation.
- Uses the authenticated session when making protected API requests.

#### `frontend/src/app/chat/[conversationId]/page.tsx`
- Defines the dynamic route for an individual conversation.
- Reads the conversation identifier from the URL path.
- Loads the chat experience for the selected conversation.
- Separates route-level handling from the interactive chat component.
- Allows each conversation to have a shareable application URL, subject to authentication and ownership checks.

#### `frontend/src/app/chat/[conversationId]/chat-client.tsx`
- Implements the interactive conversation interface.
- Loads conversation history and sends new questions to the backend chat endpoint.
- Displays user and assistant messages, loading states and errors.
- Cleans internal source markers from the visible answer and presents cited moments as YouTube timestamp links.
- Supports the conversation experience without putting chat interaction logic into the route page.

### Shared components

#### `frontend/src/components/auth-form.tsx`
- Provides the reusable authentication form UI.
- Supports the fields and actions needed by the login and signup flows.
- Keeps shared form presentation and interaction in one component.
- Reduces duplication between authentication pages.
- Works with the frontend authentication utilities to complete sign-in or registration.

### Frontend libraries and utilities

#### `frontend/src/lib/api.ts`
- Provides the shared HTTP client for communicating with the FastAPI backend.
- Reads the backend base URL from `NEXT_PUBLIC_API_URL`.
- Retrieves the current Supabase access token and attaches it as a bearer token to protected requests.
- Handles API responses and surfaces backend errors to calling components.
- Centralizes API communication so pages do not need to duplicate request setup.

#### `frontend/src/lib/auth.ts`
- Contains frontend authentication helper functions.
- Connects UI flows to the configured Supabase client.
- Provides reusable operations for sign-in, sign-up, sign-out or session-related behavior as implemented.
- Keeps authentication calls out of individual page components.
- Works alongside the Supabase browser/server clients.

#### `frontend/src/lib/supabase/client.ts`
- Creates the Supabase client intended for browser-side use.
- Uses the public Supabase project URL and publishable/anon key exposed through frontend environment variables.
- Supports browser authentication flows and client-side session access.
- Is used by frontend utilities that need to interact with Supabase from the browser.
- Must never contain the Supabase secret/service-role key.

#### `frontend/src/lib/supabase/server.ts`
- Creates the Supabase client for server-side Next.js code.
- Provides a server-context client for operations that need access to the user's server-managed session.
- Keeps server-side Supabase initialization separate from browser initialization.
- Uses only the appropriate public project configuration and session handling.
- Must not expose privileged backend credentials to the frontend bundle.

### Frontend package manifest

#### `frontend/package.json`
- Defines the frontend package metadata and npm scripts.
- Lists the Next.js, React, TypeScript and other frontend dependencies.
- Provides the commands used to run the development server and create production builds.
- Is used by Vercel to identify and install the frontend dependencies.
- Commit the package lockfile as well so installs and deployments remain reproducible.

---

## Request and ingestion workflows

### 1. Video ingestion workflow

1. The user submits a YouTube URL from the dashboard.
2. The frontend sends the request to the FastAPI video endpoint with the user's access token.
3. The backend validates the user and creates or reuses the user's video record.
4. The ingestion task extracts the transcript and updates the video's status.
5. Transcript segments are cleaned and divided into token-aware overlapping chunks.
6. The embedding service generates 384-dimensional passage vectors.
7. Chunks, timestamps, metadata and embeddings are inserted into Supabase.
8. The video is marked `ready`, after which the user can start a conversation.

The current status lifecycle is:

```text
pending
   |
   v
extracting
   |
   v
chunking
   |
   v
embedding
   |
   v
ready

Any processing stage can transition to failed on an error.
```

### 2. Chat and RAG workflow

1. The frontend sends a question with the conversation ID and Supabase access token.
2. The backend authenticates the user and verifies conversation/video ownership.
3. The question is embedded using the query mode of the multilingual E5 model.
4. Semantic vector search and keyword search retrieve candidate transcript chunks.
5. Reciprocal Rank Fusion combines the retrieval rankings.
6. The reranker scores candidates and selects the strongest passages.
7. Neighboring chunks are expanded to preserve the flow of the discussion.
8. The context and source metadata are sent to the Groq chat model.
9. The answer and cited source metadata are saved to the conversation.
10. The frontend displays the answer and clickable YouTube timestamp references.

---

## Technology stack

| Area | Technology |
|---|---|
| Frontend framework | Next.js 16 |
| Frontend language | TypeScript |
| UI library | React |
| Backend framework | FastAPI |
| Backend language | Python |
| API server | Uvicorn |
| Authentication | Supabase Auth |
| Database | PostgreSQL (Supabase) |
| Vector storage | pgvector |
| Transcript extraction | `youtube-transcript-api` |
| Embedding model | `intfloat/multilingual-e5-small` |
| Reranker model | `BAAI/bge-reranker-v2-m3` |
| Retrieval | Vector search + keyword search + RRF |
| LLM provider | Groq |
| Config and validation | Pydantic Settings |
| Frontend hosting | Vercel |
| Backend hosting | Render |

---

## Environment configuration

### Backend environment

Create `backend/.env` for local development:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_SECRET_KEY=your_server_side_supabase_secret
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b

# Add the frontend/CORS settings required by your config.py
FRONTEND_URL=http://localhost:3000
ENVIRONMENT=development
```

Use the exact variable names expected by `backend/app/core/config.py`. If the configuration has additional CORS settings, configure those as well.

### Frontend environment

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api/v1
NEXT_PUBLIC_SUPABASE_URL=your_supabase_project_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_publishable_or_anon_key
```

Use the variable names referenced by the current frontend Supabase client files. The `NEXT_PUBLIC_` prefix means the value can be exposed in the browser; never put a secret/service-role key in a frontend environment variable.

---

## Local development setup

### Prerequisites

- Python compatible with the backend dependencies.
- Node.js and npm.
- A Supabase project with the required database schema and pgvector extension.
- A Groq API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/SunoAI.git
cd SunoAI
```

### 2. Set up the backend

From the repository root:

```powershell
cd backend

# Activate your existing virtual environment, or create one:
python -m venv .venv
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create `backend/.env` using the environment template above.

Start the backend:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI's interactive API documentation is normally available at:

```text
http://127.0.0.1:8000/docs
```

### 3. Set up the frontend

Open a second terminal:

```powershell
cd frontend
npm install
```

Create `frontend/.env.local` using the environment template above.

Start Next.js:

```powershell
npm run dev
```

Open:

```text
http://localhost:3000
```

---

## Database overview

SunoAI uses Supabase PostgreSQL for persistent application data.

| Table / database object | Purpose |
|---|---|
| `videos` | Stores the user's YouTube video record, metadata and ingestion status. |
| `transcript_chunks` | Stores cleaned transcript chunks, timestamps, language metadata and 384-dimensional embeddings. |
| `conversations` | Stores a user's conversation against an ingested video and its response-language preference. |
| `messages` | Stores user and assistant messages, source metadata and token usage. |
| `match_transcript_chunks` | PostgreSQL RPC used for semantic similarity search over transcript embeddings. |
| `search_transcript_chunks` | PostgreSQL RPC for keyword-based transcript retrieval, when the keyword-search migration is installed. |

The vector-search RPC uses the pgvector embedding column. The keyword-search RPC depends on the corresponding full-text search migration being applied in the Supabase project.

Row Level Security (RLS) policies should protect user-owned records. The backend must also explicitly verify ownership because it uses a privileged server-side Supabase credential for database operations.

---

## Deployment

The intended production deployment separates the frontend and backend.

### Frontend — Vercel

- Import the GitHub repository into Vercel.
- Set the project Root Directory to `frontend`.
- Configure the frontend environment variables in Vercel.
- Set `NEXT_PUBLIC_API_URL` to the deployed Render API base URL ending in `/api/v1`.
- Deploy the Next.js application.

### Backend — Render

- Create a Render Web Service connected to the same GitHub repository.
- Set the Root Directory to `backend`.
- Build command: `pip install -r requirements.txt`
- Start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

- Add the backend environment variables in the Render dashboard.
- Set the frontend origin in the backend CORS configuration.
- Configure a health-check path supported by the FastAPI application.

### Production considerations

The embedding and reranking models are loaded by the backend and consume memory. Choose a Render instance with enough RAM for both models and concurrent API work. The current FastAPI background-task ingestion approach is suitable for an initial deployment, but a dedicated background worker/queue is a future reliability improvement for long-running ingestion jobs.

---

## Security notes

- Never commit `.env`, `.env.local`, API keys, Supabase secret keys or service-role credentials.
- Use the Supabase publishable/anon key only in the frontend where required.
- Keep the Supabase secret/service-role key exclusively in the backend environment.
- Validate Supabase access tokens on protected backend endpoints.
- Check user ownership for every video, conversation and message operation performed with privileged backend credentials.
- Configure CORS to allow only the intended frontend origins in production.
- Do not log access tokens, API keys or other credentials.
- Keep local virtual environments, model caches, `node_modules` and generated build output out of Git.

---

## Project status

SunoAI's core application is organized around transcript ingestion, hybrid retrieval and conversational question answering. The deployment target is Vercel for the Next.js frontend, Render for the FastAPI backend, and Supabase for authentication and persistent storage.

Optional text-to-speech and a dedicated ingestion worker are kept separate from the core application workflow.
