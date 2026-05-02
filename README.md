# TrendSight AI (NewsAgent)

A professional AI-powered news research web application. It fetches live news from Google News RSS, analyzes the content with the Groq LLM to generate summaries, analyzes sentiment, detects biases, and predict future trends.

## Features

- **Live News Fetching:** Gets the latest news on any topic without needing a News API key.
- **AI Analysis:** Summarizes articles and detects positive/negative/neutral sentiment.
- **Social Media Generation:** Automatically drafts LinkedIn posts and Tweets.
- **Fact Checker & Bias Detector:** Analyzes texts for political/ideological bias and logical fallacies.
- **Future Trend Predictor:** Acts as a futurist agent to output short/long-term impacts and risks.
- **Chat with News:** Ask questions against the retrieved news context.

## Prerequisites

- [Python 3.8+](https://www.python.org/downloads/)
- [Git](https://git-scm.com/)

---

## Step-by-Step Installation Guide

Follow these commands in your terminal to get the application running on your local machine.

### 1. Clone the Repository
Download the project to your local machine.
```bash
git clone <your-github-repository-url>
cd <your-repository-folder-name>
```

### 2. Create a Virtual Environment
It is highly recommended to use a virtual environment to avoid dependency conflicts.
```bash
python -m venv venv
```

### 3. Activate the Virtual Environment
Activate the environment you just created.

**On Windows:**
```bash
venv\Scripts\activate
```

**On macOS / Linux:**
```bash
source venv/bin/activate
```

### 4. Install Requirements (Dependencies)
Download and install all necessary Python packages.
```bash
pip install -r requirements.txt
```

### 5. Setup Environment Variables
Copy the `.env.example` file to create your own `.env` file where you'll store your API keys safely.

**On Windows:**
```bash
copy .env.example .env
```

**On macOS / Linux:**
```bash
cp .env.example .env
```

Open the newly created `.env` file and add your actual Groq API key:
```env
GROQ_API_KEY=your_actual_groq_api_key_here
```
*(Note: You can get a free API key from [Groq Console](https://console.groq.com/keys). The app uses Google News RSS, so no separate News API key is required.)*

### 6. Run the Application
Start the FastAPI backend server.
```bash
python -m uvicorn main:app --reload
```

### 7. Access the Web App
Open your web browser and navigate to the application:
```text
http://127.0.0.1:8000
```

*(Optionally, you can check the API health at `http://127.0.0.1:8000/health` or view the Swagger documentation at `http://127.0.0.1:8000/docs`)*

---

## Troubleshooting

- **`uvicorn: command not found`**: Ensure your virtual environment is activated and you have run `pip install -r requirements.txt`. Optionally, you can run the server using `python -m uvicorn main:app --reload`.
- **`Groq API Error`**: Double check that your `GROQ_API_KEY` is properly set in the `.env` file and has not expired.
- **`Read timed out` or Fetch Agent Error**: Sometimes Google News takes longer to respond. The internal Fetch Agent includes automatic retries. If it completely fails, verify your internet connection.
