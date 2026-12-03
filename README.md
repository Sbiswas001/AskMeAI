# AskMeAI — Your AI-Powered Interactive Portfolio

\<p align="center">
&#x20; \<b>One link. One conversation. Everything about a candidate.\</b>
\</p>

AskMeAI is an AI-powered interactive portfolio assistant designed to help recruiters, HR professionals, and interviewers explore a candidate's professional profile through natural-language conversations.

Instead of navigating through multiple resume documents and portfolio pages, recruiters can simply interact with AskMeAI and ask questions about the candidate's education, technical skills, projects, experience, and career interests.

Built using Python, Groq API, and LLM-powered workflows, AskMeAI aims to transform a traditional static resume into an interactive, intelligent professional portfolio.

---

## What Makes AskMeAI Different?

Traditional resumes provide information in a static format. AskMeAI makes that information conversational.

Recruiters can ask questions such as:

- Tell me about Arkapravo.
- What are his strongest technical skills?
- Explain his experience with Python and SQL.
- What projects has he worked on?
- Tell me about his data warehousing project.
- How does his technical background align with a particular job description?

The assistant uses the candidate's resume as its primary knowledge source and generates contextual responses using an LLM.

**The core principle:** Answers should be grounded in the candidate's actual information, not fabricated qualifications or experience.

## Key Features

### 1. AI-Powered Resume-Based Conversations

- Natural-language interaction with an AI portfolio assistant.
- Context-aware responses using resume information.
- Maintains conversation history during the active CLI session.
- Streaming responses for a more interactive experience.

### 2. Intelligent Intent Detection

- Identifies whether a recruiter wants normal portfolio information or job-description-based evaluation.
- Uses an LLM-based intent classification workflow.
- Routes requests through different processing paths.

### 3. Resume Parsing and Structured Knowledge

- Extracts text from PDF resumes using PyPDF.
- Converts resume information into structured JSON using an LLM.
- Uses structured information as the knowledge source for subsequent AI operations.

### 4. Experimental Resume–Job Description Matching

- Accepts a job description from the recruiter.
- Extracts relevant job requirements into a structured JSON representation.
- Compares candidate information against job requirements.
- Generates an evaluation covering matching skills, missing requirements, relevant experience, and overall suitability.

*Note: The resume-matching workflow is currently experimental and undergoing refinement.*

---

## Technology Stack

| Technology    | Purpose                   |
| ------------- | ------------------------- |
| Python        | Core application logic    |
| Groq API      | LLM inference             |
| Qwen          | Language model            |
| FastAPI       | Backend API foundation    |
| Pydantic      | Structured data schemas   |
| PyPDF         | PDF resume extraction     |
| Python-dotenv | Environment configuration |
| Uvicorn       | ASGI server               |

## System Architecture

The current prototype follows a modular architecture that separates user interaction, intent detection, LLM communication, and resume processing.

```text
                 Recruiter / HR
                       |
                       v
                User Input (CLI)
                       |
                       v
                 Intent Detection
                       |
              +--------+--------+
              |                 |
              v                 v
         Normal Chat       Job Matching
              |                 |
              v                 v
         Chat Handler      JD Extraction
              |                 |
              v                 v
         Resume Context    Structured JD
              |                 |
              v                 v
          Groq API         Resume Evaluation
              |                 |
              v                 v
       Streaming Answer    Match Evaluation
              |                 |
              +--------+--------+
                       |
                       v
                  User Output
```

### Resume Processing Workflow

```text
PDF Resume
    |
    v
PyPDF Extraction
    |
    v
Raw Resume Text
    |
    v
LLM-Based Structuring
    |
    v
Structured Resume JSON
    |
    v
AskMeAI Knowledge Source
```

---

## Project Structure

```text
AskMeAI/
│
├── app/
│   ├── core/
│   │   ├── client.py
│   │   ├── chat_handler.py
│   │   ├── intent_search.py
│   │   └── user_intent_check.py
│   │
│   ├── routes/
│   │   └── chats.py
│   │
│   ├── schemas/
│   │   ├── job_schema.py
│   │   └── resume_schema.py
│   │
│   ├── services/
│   │   ├── resume_parse.py
│   │   └── resume_format.py
│   │
│   └── main.py
│
├── data/
│   └── [Your resume PDF]
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.14 or compatible environment as specified in the project configuration.
- A Groq API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/AskMeAI.git
cd AskMeAI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows:**

```powershell
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

The project dependencies are specified in `app/pyproject.toml`.

Using UV:

```bash
cd app
uv sync
cd ..
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
groq_api_key=YOUR_GROQ_API_KEY
```

Never commit your API key to GitHub.

### 5. Add your resume

Place your PDF resume inside:

```text
data/Arkapravo_Roy_AI_GenAI_Resume.pdf
```

Update the filename in the application if yours is different.

### 6. Run AskMeAI

From the project root:

```bash
python -m app.core.user_intent_check
```

Start interacting with AskMeAI through the terminal.

Type `exit` to end the conversation.

---

## Engineering Concepts Explored

This project is also a practical exploration of AI Engineering concepts:

- LLM API integration.
- System and user prompt design.
- Intent classification.
- Prompt chaining.
- Structured LLM outputs using JSON.
- Resume information extraction.
- Conversation history management.
- Token streaming.
- Conditional execution workflows.
- Separation of concerns in Python applications.
- API development foundations with FastAPI.

## Development Roadmap

AskMeAI is being developed incrementally.

- [x] Groq API integration.
- [x] PDF resume extraction.
- [x] LLM-based resume structuring.
- [x] Resume-based conversational prototype.
- [x] LLM-based intent detection.
- [x] Streaming responses.
- [x] Basic conversation history.
- [x] Initial JD extraction and resume evaluation workflow.
- [x] Improve resume-JD matching reliability.
- [x] Validate LLM outputs against Pydantic schemas.
- [ ] Complete FastAPI integration.
- [ ] Build an interactive frontend.
- [ ] Implement isolated conversation sessions.
- [ ] Deploy the application publicly.

## Future Vision

The long-term goal is to turn AskMeAI into a publicly accessible AI portfolio that can represent a candidate professionally.

Potential improvements include:

- A modern conversational web interface.
- Project-specific knowledge sources.
- Better context retrieval as the knowledge base grows.
- Session-based conversation management.
- More reliable, evidence-based job compatibility analysis.
- Public deployment with a shareable portfolio URL.

---

## About the Developer

**Arkapravo Roy**

Computer Science and Engineering undergraduate at Government College of Engineering and Ceramic Technology (GCECT).

Interested in AI Engineering, Applied AI, Backend Development, and Data Engineering.

Currently exploring how LLMs, APIs, structured data, and backend systems can be combined to build practical AI applications.

**AskMeAI is part of my ongoing AI Engineering learning journey, built with an emphasis on understanding the underlying engineering rather than relying entirely on high-level frameworks.**

---

## Contributing

This is currently a personal learning and portfolio project. Suggestions, feedback, and technical discussions are welcome.

## License

A license can be added once the project's distribution and usage terms are decided.
