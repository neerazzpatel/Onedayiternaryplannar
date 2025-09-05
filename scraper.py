import json
from serpapi import GoogleSearch
from firecrawl import FirecrawlApp as FireCrawl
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
def generate_query(memory_json, city, input_data):
    """Generates a search query using an LLM."""
    system_message = SystemMessage(content=f"""
    You are an intelligent query generator. Based on the user's preferences and the city:
    Memory JSON: {json.dumps(memory_json)}
    City: {city}
    Input Data: {input_data}
    The user preferences taken into consideration are the things to do in the city, restraunt, and top attractions.
    Is should not include budget, time, and travel mode.
    Generate a concise Google search query for top attractions in the city.
    Only return the search query and nothing else apart from the query.
    The response should be a single line of text which i can directly paste into Google.
    The search query should be very short like a human will search on Google.
    """)
    response = llm.invoke([system_message])
    return response.content.strip()  # The generated query

# Function to fetch search results using SerpAPI
def fetch_search_results(query, serp_api_key):
    """Fetches search results using SerpAPI."""
    search = GoogleSearch({
        "q": query,
        "num": 1,  # Get the first result
        "api_key": ""
    })
    results = search.get_dict()
    if "organic_results" in results and results["organic_results"]:
        first_result = results["organic_results"][0]
        return {
            "title": first_result.get("title"),
            "url": first_result.get("link"),
            "snippet": first_result.get("snippet")
        }
    return None

# Function to scrape data using FireCrawl
def scrape_website(url, firecrawl_api_key):
    """Scrapes the website content using FireCrawl."""
    crawler = FireCrawl(api_key=firecrawl_api_key)
    response = crawler.scrape_url(url)
    return response # The scraped data
    

# Main function
def main():
    # Inputs
    memory_json = {
        "preferences": {
            "categories": ["historical", "cultural"],
            "budget": "medium",
            "travel_mode": "public transport"
        }
    }
    city = "Delhi"
    user_input = "Find top attractions for a day trip."

    # Step 1: Generate Query
    query = generate_query(memory_json, city, user_input)
    print(f"Generated Query: {query}")

    # Step 2: Fetch Search Results
    serp_api_key = ""  # Replace with your API key
    search_results = fetch_search_results(query, serp_api_key)
    if not search_results:
        print("No search results found.")
        return
    print(f"Top Search Result: {search_results}")

    # Step 3: Scrape Website Data
    url = search_results["url"]
    firecrawl_api_key = ""  # Replace with your FireCrawl API key
    scraped_data = scrape_website(url, firecrawl_api_key)
    if not scraped_data:
        print("Failed to scrape the website.")
        return
    print(f"Scraped Data: {scraped_data}")

    # Step 4: Update JSON Memory
    # memory_json["places_to_visit"] = scraped_data
    print(f"Updated Memory JSON: {json.dumps(memory_json, indent=2)}")

if __name__ == "__main__":
    main()
