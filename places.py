import json
# from serpapi import GoogleSearch
# from firecrawl import FirecrawlApp as FireCrawl
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage

# Initialize LLM
llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.7,
    groq_api_key=""  # Replace with your API key
)

# Function to generate query using LLM
def generate_places_query(memory_json, city, input_data):
    """Generates a search query using an LLM."""
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant responsible for generating a query for finding places in a city.
    The user has given the following memory JSON:
    {json.dumps(json_memory)}

    Based on this memory, construct a query string that can be used to search for relevant places using the Google Places API.
    The query should consider user preferences, city name, and anything relevant provided in the memory.
    Respond only with the query string in a JSON format:
    {{
        "query": "<Your Generated Query>"
    }}
    Make sure to give your responses in the JSON format as shown above and nothing else. 
    This is to ensure that the response can be easily parsed and used by the central decision maker.
    """)
    response = llm.invoke([system_message])
    query_data = json.loads(response.content)
    return query_data.get("query")

