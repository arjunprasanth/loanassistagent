from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END

from agents.nodes import car_info_node, social_email_node, web_marketing_node

# Define the State
class MarketingState(TypedDict):
    make: str
    model: str
    year: int
    car_info: Optional[str]
    email_copy: Optional[str]
    social_media_copy: Optional[str]
    web_copy: Optional[str]

# Create the graph
workflow = StateGraph(MarketingState)

# Add nodes
workflow.add_node("car_info_agent", car_info_node)
workflow.add_node("social_email_agent", social_email_node)
workflow.add_node("web_marketing_agent", web_marketing_node)

# Add edges
# The flow is:
# START -> Car Info Agent -> (Social/Email Agent AND Web Marketing Agent) -> END
workflow.add_edge(START, "car_info_agent")
workflow.add_edge("car_info_agent", "social_email_agent")
workflow.add_edge("car_info_agent", "web_marketing_agent")
workflow.add_edge("social_email_agent", END)
workflow.add_edge("web_marketing_agent", END)

# Compile the graph
app = workflow.compile()
