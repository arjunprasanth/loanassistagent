from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.tools import DuckDuckGoSearchRun
from pydantic import BaseModel, Field

# Initialize our LLM
def get_llm():
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.7)

# Tools
search_tool = DuckDuckGoSearchRun()

def car_info_node(state):
    """Agent 1: Collects information about the car."""
    llm = get_llm()
    make = state["make"]
    model = state["model"]
    year = state["year"]
    
    # We will use the DuckDuckGo search tool to gather details
    query = f"{year} {make} {model} features, specs, and selling points"
    try:
        search_results = search_tool.invoke(query)
    except Exception as e:
        print(f"Search failed (falling back to LLM knowledge): {e}")
        search_results = f"Search failed. Rely on your internal knowledge base to write the summary for the {year} {make} {model}."
    
    prompt = ChatPromptTemplate.from_template(
        "You are an expert car researcher. Your task is to summarize the key features, "
        "specifications, and unique selling propositions (USPs) of the {year} {make} {model}. "
        "Use the following search results to compile a comprehensive but concise summary "
        "that marketing teams can use.\n\nSearch Results:\n{search_results}\n\nSummary:"
    )
    
    chain = prompt | llm
    result = chain.invoke({
        "year": year,
        "make": make,
        "model": model,
        "search_results": search_results
    })
    
    return {"car_info": result.content}

class SocialEmailOutput(BaseModel):
    social_media_copy: str = Field(description="The social media post copy")
    email_copy: str = Field(description="The email campaign copy")

def social_email_node(state):
    """Agent 2: Writes Social Media and Email copy based on the car info."""
    llm = get_llm().with_structured_output(SocialEmailOutput)
    make = state["make"]
    model = state["model"]
    year = state["year"]
    car_info = state["car_info"]
    
    prompt = ChatPromptTemplate.from_template(
        "You are a master copywriter specializing in social media and email marketing. "
        "Your task is to write engaging copy for the {year} {make} {model}.\n\n"
        "Here is the research about the car:\n{car_info}\n\n"
        "1. Write an exciting, visually-driven social media post (e.g. for Instagram/Facebook) including hashtags.\n"
        "2. Write a highly converting email campaign to send to potential buyers. Include a subject line.\n"
    )
    
    chain = prompt | llm
    result = chain.invoke({
        "year": year,
        "make": make,
        "model": model,
        "car_info": car_info
    })
    
    return {
        "social_media_copy": result.social_media_copy,
        "email_copy": result.email_copy
    }

def web_marketing_node(state):
    """Agent 3: Writes web marketing/landing page copy."""
    llm = get_llm()
    make = state["make"]
    model = state["model"]
    year = state["year"]
    car_info = state["car_info"]
    
    prompt = ChatPromptTemplate.from_template(
        "You are a high-end web copywriter. Write the landing page copy for the {year} {make} {model}. "
        "Format it in Markdown.\n\n"
        "It should include:\n"
        "- A catchy Hero Headline\n"
        "- A compelling subheadline\n"
        "- 3 Key Features/Benefits sections based on the research\n"
        "- A strong Call-to-Action (CTA)\n\n"
        "Here is the research about the car:\n{car_info}\n\nLanding Page Copy:"
    )
    
    chain = prompt | llm
    result = chain.invoke({
        "year": year,
        "make": make,
        "model": model,
        "car_info": car_info
    })
    
    return {"web_copy": result.content}
