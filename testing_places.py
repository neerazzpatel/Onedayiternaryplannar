import requests
import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage

def get_places(city, query, api_key, max_results, types):
  """
  Fetches a list of places in a city using the Google Places API.

  Args:
    city: The name of the city.
    query: The search query for places.
    api_key: Your Google Maps API key.

  Returns:
    A list of dictionaries, where each dictionary represents a place and 
    contains information like name, address, and a short description.
  """

  url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?" \
        f"query={query}+{city}&key={api_key}" \
        f"&types={types}"

  try:
    response = requests.get(url)
    response.raise_for_status()  # Raise an exception for bad status codes

    data = response.json()

    if data['status'] == 'OK':
      places = []
      for result in data['results'][:max_results]:
        place = {
            'name': result['name'],
            'address': result.get('formatted_address'),
            'description': result.get('vicinity') or result.get('name'),
            'types': result.get('types'),  # Use vicinity or name as description
            'latitude': result['geometry']['location']['lat'],
            'longitude': result['geometry']['location']['lng']
        }
        places.append(place)
      return places
    else:
      print(f"Error: {data['status']}")
      return []

  except requests.exceptions.RequestException as e:
    print(f"Error: {e}")
    return []

# Initialize LLM
places_llm = ChatGroq(
    model_name="llama3-70b-8192",
    temperature=0.7,
    groq_api_key=""  # Replace with your API key
)

# Function to generate query using LLM
def generate_places_query(memory_json, input_data):
    """Generates a search query using an LLM."""
    system_message = SystemMessage(content=f"""
    You are an intelligent assistant responsible for generating a query for finding places in a city.
    The user has given the following memory JSON:
    {json.dumps(json_memory)}
    You have input data: {input_data}, city is mentioned in the memory_json if required and memory as {memory_json}.
    Based on these, construct a query string and a types string that can be used to search for relevant places using the Google Places API.
    The query should consider user preferences, city name, and anything relevant provided in the memory.
    You can only specify place types from a predefined list provided by Google. You cannot create custom place types.
    You can specify up to 10 different place types in a single request.
    Respond only with the query string in a JSON format:
    {{
        "city": "<Your Generated City>",
        "query": "<Your Generated Query>"
        "types": "<Your Generated Types>"
    }}
    Make sure to give your responses in the JSON format as shown above and nothing else. 
    This is to ensure that the response can be easily parsed and used by the central decision maker.
    Your reponse will be only JSON format and no other explanation. 
    """)

    response = places_llm.invoke([system_message])
    query_data = json.loads(response.content)

    city = query_data["city"]
    query = query_data["query"]
    types = query_data["types"]
    api_key = ""  # Google Maps API key
    max_results = 5 
    url = f"https://maps.googleapis.com/maps/api/place/textsearch/json?" \
        f"query={query}+{city}&key={api_key}" \
        f"&types={types}"

    try:
      response = requests.get(url)
      response.raise_for_status()  # Raise an exception for bad status codes

      data = response.json()

      if data['status'] == 'OK':
        places = []
        for result in data['results'][:max_results]:
          place = {
              'name': result['name'],
              'address': result.get('formatted_address'),
              'description': result.get('vicinity') or result.get('name'),
              'types': result.get('types'),  # Use vicinity or name as description
              'latitude': result['geometry']['location']['lat'],
              'longitude': result['geometry']['location']['lng']
          }
          places.append(place)
        return places
      else:
        print(f"Error: {data['status']}")
        return []

    except requests.exceptions.RequestException as e:
      print(f"Error: {e}")
      return []




    return query_data
json_memory = {
    "user_preferences": {
        "interests": ["historical sites", "museums", "parks"],
        "food_preferences": ["vegetarian", "vegan"],
        "activity_level": "moderate"
    },
    "previous_visits": [
        {
            "city": "New Delhi",
            "places_visited": ["India Gate", "Qutub Minar", "Lotus Temple"]
        },
        {
            "city": "Agra",
            "places_visited": ["Taj Mahal", "Agra Fort"]
        }
    ],
    "current_trip": {
        "destination": "Beohari, Madhya Pradesh, India",
        "duration": "3 days",
        "travel_companions": ["family"]
    }
}

# Example usage

query_data = generate_places_query(json_memory, "Find historical sites in Beohari")
city = query_data["city"]
query = query_data["query"]
types = query_data["types"]
api_key = ""  # Google Maps API key
max_results = 5 
places = get_places(city, query, api_key, max_results, types)


if places:
  for place in places:
    print(f"Name: {place['name']}")
    print(f"Address: {place['address']}")
    print(f"Description: {place['description']}")
    print(f"Types: {', '.join(place['types'])}")
    print(f"Latitude: {place['latitude']}")
    print(f"Longitude: {place['longitude']}")
    print("-" * 20)