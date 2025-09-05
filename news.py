import requests
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage

# Initialize LLM
llm_api_key = ""
llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.7,
    groq_api_key=llm_api_key
)
def fetch_news(city, date, api_key):
    url = f"https://newsapi.org/v2/everything?q={city}&from={date}&to={date}&sortBy=popularity&apiKey={api_key}"
    response = requests.get(url)
    if response.status_code == 200:
        articles = response.json().get("articles", [])
        return [
            {
                "title": article["title"],
                "description": article["description"],
                "url": article["url"]
            } for article in articles
        ]
    else:
        return f"Error: {response.status_code}, {response.text}"

def summarize_news(articles):
    for article in articles:
        # Prepare system message for summarization
        system_message = SystemMessage(content=f"""
        Summarize the following news description in 2-3 sentences:
        {article['description']}
        """)
        # Invoke LLM for summarization
        response = llm.invoke([system_message])
        article["summary"] = response.content
    return articles

# Example Usage
city = "Delhi"
date = "2025-01-01"
api_key = ""
news = fetch_news(city, date, api_key)

if news:
    news = summarize_news(news)
    for idx, article in enumerate(news, 1):
        print(f"{idx}. {article['title']}\nSummary: {article['summary']}\nRead more: {article['url']}\n")
else:
    print("No news available.")
