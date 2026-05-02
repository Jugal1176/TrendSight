from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
from groq import Groq
import html
import os
from dotenv import load_dotenv

load_dotenv()
import re
import json
import urllib.parse
from datetime import datetime
import time

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fixed API Key initialization
DEFAULT_GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_API_KEY = DEFAULT_GROQ_API_KEY
USE_GROQ = bool(GROQ_API_KEY)

client = Groq(api_key=GROQ_API_KEY) if USE_GROQ else None

HISTORY_FILE = Path(__file__).parent / "history.json"

def load_history():
    try:
        if HISTORY_FILE.exists():
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return []

def save_history(entry):
    try:
        history = load_history()
        history.insert(0, entry)
        history = history[:20]
        HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")
    except OSError:
        pass

def clean_html(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()

def call_groq_demo(prompt, system=None):
    return "API Key not configured properly. This is a demo response."

def call_groq(prompt, system=None):
    if not USE_GROQ:
        return call_groq_demo(prompt, system)

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        chat = client.chat.completions.create(
            messages=messages,
            model="llama-3.3-70b-versatile",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Groq API error: {exc}")

    if not chat.choices or not getattr(chat.choices[0], 'message', None):
        raise HTTPException(status_code=502, detail="Groq API error: invalid response")

    return chat.choices[0].message.content

class TopicRequest(BaseModel):
    topic: str

class ChatRequest(BaseModel):
    question: str
    context: str

class TextRequest(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def root():
    html_path = Path(__file__).parent / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))

@app.get("/health")
async def health():
    return {"status": "OK"}

@app.get("/history")
async def get_history():
    return load_history()

def fetch_rss_news(topic: str):
    rss_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(topic)}&hl=en-IN&gl=IN&ceid=IN:en"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"}
    
    for attempt in range(3):
        try:
            response = requests.get(rss_url, headers=headers, timeout=30)
            response.raise_for_status()
            break
        except Exception as exc:
            if attempt == 2:
                raise HTTPException(status_code=502, detail=f"Fetch Agent Error: {exc}")
            time.sleep(2)

    try:
        root_el = ET.fromstring(response.content)
    except ET.ParseError:
        raise HTTPException(status_code=502, detail="Fetch Agent: Invalid RSS feed.")

    channel = root_el.find("channel")
    if channel is None:
        raise HTTPException(status_code=502, detail="Fetch Agent: Unexpected RSS format.")

    items = channel.findall("item")[:5]
    if not items:
        raise HTTPException(status_code=404, detail="Fetch Agent: No articles found.")

    raw_articles = []
    for item in items:
        title = clean_html(item.findtext("title", ""))
        link = item.findtext("link", "")
        pub_date = item.findtext("pubDate", "")[:16]
        source_el = item.find("source")
        source = source_el.text if source_el is not None else "Google News"
        description = clean_html(item.findtext("description", ""))
        content = description or title
        raw_articles.append({
            "title": title, "link": link, "pub_date": pub_date,
            "source": source, "content": content
        })
    return raw_articles

@app.post("/fetch-news")
async def fetch_news(req: TopicRequest):
    topic = req.topic.strip()
    if not topic: raise HTTPException(status_code=400, detail="Topic empty")
    
    raw_articles = fetch_rss_news(topic)
    
    results = []
    all_text = ""
    for article in raw_articles:
        summary = call_groq(
            f"Summarize this news in exactly 3 bullet points. Be concise:\n\nTitle: {article['title']}\n\n{article['content']}",
            system="You are a news analyst. Summarize clearly."
        )
        sentiment_raw = call_groq(
            f"Analyze the sentiment of this news headline and content. Reply with ONLY one word: Positive, Negative, or Neutral.\n\nTitle: {article['title']}\n{article['content']}",
            system="You are a sentiment analyzer. Reply with exactly one word only: Positive, Negative, or Neutral."
        )
        sentiment = sentiment_raw.strip().split()[0] if sentiment_raw else "Neutral"
        if sentiment not in ["Positive", "Negative", "Neutral"]: sentiment = "Neutral"

        all_text += f"\n- {article['title']}: {summary}"
        results.append({
            "title": article["title"], "source": article["source"], "url": article["link"],
            "publishedAt": article["pub_date"], "summary": summary, "sentiment": sentiment,
        })

    sentiments = {"Positive": 0, "Negative": 0, "Neutral": 0}
    for r in results: sentiments[r["sentiment"]] = sentiments.get(r["sentiment"], 0) + 1

    linkedin_post = call_groq(f"Write a professional LinkedIn post about '{topic}' based on these summaries. Add hashtags:\n\n{all_text}", system="You are a LinkedIn writer.")
    tweet = call_groq(f"Write a punchy tweet about '{topic}'. Include hashtags:\n\n{all_text}", system="You are a Twitter expert.")

    context_for_chat = "\n\n".join([f"Title: {r['title']}\nSummary: {r['summary']}" for r in results])
    save_history({"topic": topic, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "article_count": len(results), "sentiments": sentiments, "linkedin_post": linkedin_post})

    return {
        "articles": results, "linkedin_post": linkedin_post, "tweet": tweet,
        "sentiments": sentiments, "context": context_for_chat,
        "pipeline": [
            {"agent": "Fetch Agent", "status": "success", "detail": f"Retrieved {len(results)} articles"},
            {"agent": "Analysis Agent", "status": "success", "detail": "Summarized articles + sentiment"},
            {"agent": "Writer Agent", "status": "success", "detail": "Generated LinkedIn post + Tweet"},
        ]
    }

@app.post("/chat")
async def chat_with_news(req: ChatRequest):
    if not req.question or not req.context: raise HTTPException(status_code=400, detail="Missing data.")
    answer = call_groq(
        f"Based on these news articles, answer this question: {req.question}\n\nNews context:\n{req.context}",
        system="You are a helpful news analyst. Answer based only on the provided context."
    )
    return {"answer": answer}

@app.post("/analyze-bias")
async def analyze_bias(req: TextRequest):
    if not req.text.strip(): raise HTTPException(status_code=400, detail="Text missing.")
    prompt = f"Analyze the following text for political or ideological bias, clickbait/sensationalism, and logical fallacies. Provide a structured 'Credibility & Bias Scorecard' with bullet points, pointing out specific examples from the text if any.\n\nText:\n{req.text}"
    analysis = call_groq(prompt, system="You are an expert investigative journalist and fact-checker. Provide structured markdown output.")
    return {"analysis": analysis}

@app.post("/predict-trends")
async def predict_trends(req: TopicRequest):
    topic = req.topic.strip()
    if not topic: raise HTTPException(status_code=400, detail="Topic missing")
    
    # Fetch real live news to ground the prediction
    try:
        raw_articles = fetch_rss_news(topic)
    except HTTPException:
        # If no news found, just use the topic name
        raw_articles = [{"title": f"General knowledge about {topic}", "content": "No live news available right now."}]
        
    context = "\n".join([f"Headline: {a['title']}\nContent: {a['content']}" for a in raw_articles])
    
    prompt = f"Based on the following recent news about '{topic}', act as a professional Futurist Agent and provide a Predictive Impact Report.\n\nOutline the following using markdown headers:\n### 📈 Short-term Impacts (Next 6 months)\n### 🚀 Long-term Predictions (Next 5 years)\n### ⚠️ Potential Risks & Bottlenecks\n\nRecent News Context:\n{context}"
    prediction = call_groq(prompt, system="You are an elite Futurist and Market Trend Analyst. Format output using markdown.")
    
    return {"prediction": prediction}
