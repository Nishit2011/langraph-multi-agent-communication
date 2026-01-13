"""
Retail Multi-Agent System Demo
==============================
A simple demonstration of agent-to-agent communication in a retail context.

Architecture:
    Customer Query
         │
         ▼
    ┌─────────────┐
    │ Coordinator │ ◄── Orchestrates the conversation
    │    Agent    │
    └─────────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌─────────┐ ┌─────────────┐
│Inventory│ │ Fulfillment │
│  Agent  │ │    Agent    │
└─────────┘ └─────────────┘
         │
         ▼
    Combined Response
"""

from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, END
import operator
import os
from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# State Definition - Shared state that agents read/write to communicate
# =============================================================================

class RetailState(TypedDict):
    """Shared state for agent communication"""
    customer_query: str
    product_id: str
    order_id: str
    
    # Agent responses - this is how agents "talk" to each other
    inventory_response: str
    fulfillment_response: str
    
    # Message history to track agent interactions
    agent_messages: Annotated[list[str], operator.add]
    
    # Final response to customer
    final_response: str


# =============================================================================
# Mock Data - Simulating retail backend systems
# =============================================================================

INVENTORY_DATA = {
    "SKU-001": {"name": "Silk Robe", "stock": 45, "warehouse": "Columbus, OH"},
    "SKU-002": {"name": "Lace Bralette", "stock": 0, "warehouse": "N/A"},
    "SKU-003": {"name": "Cotton PJ Set", "stock": 120, "warehouse": "Reynoldsburg, OH"},
}

ORDER_DATA = {
    "ORD-1001": {"status": "shipped", "carrier": "UPS", "eta": "Jan 15", "product": "SKU-001"},
    "ORD-1002": {"status": "processing", "carrier": "pending", "eta": "Jan 18", "product": "SKU-003"},
    "ORD-1003": {"status": "delivered", "carrier": "FedEx", "eta": "Delivered Jan 10", "product": "SKU-001"},
}


# =============================================================================
# Agent Definitions - Each agent is a node in the graph
# =============================================================================

def coordinator_agent(state: RetailState) -> dict:
    """
    Coordinator Agent: Parses the query and decides what info is needed.
    This agent orchestrates by setting up context for other agents.
    """
    query = state["customer_query"].lower()
    
    # Simple intent detection
    needs_inventory = any(word in query for word in ["stock", "available", "have", "inventory"])
    needs_fulfillment = any(word in query for word in ["order", "shipping", "delivery", "where", "status"])
    
    message = f"[COORDINATOR] Received query: '{state['customer_query']}'"
    message += f"\n[COORDINATOR] → Routing to: "
    
    routes = []
    if needs_inventory:
        routes.append("Inventory Agent")
    if needs_fulfillment:
        routes.append("Fulfillment Agent")
    if not routes:
        routes = ["Both agents (general inquiry)"]
    
    message += ", ".join(routes)
    
    return {
        "agent_messages": [message]
    }


def inventory_agent(state: RetailState) -> dict:
    """
    Inventory Agent: Checks product availability.
    Reads product_id from shared state, writes inventory_response for other agents.
    """
    product_id = state.get("product_id", "")
    
    # Check inventory
    if product_id in INVENTORY_DATA:
        product = INVENTORY_DATA[product_id]
        if product["stock"] > 0:
            response = f"✓ '{product['name']}' is IN STOCK ({product['stock']} units at {product['warehouse']})"
        else:
            response = f"✗ '{product['name']}' is currently OUT OF STOCK"
    else:
        # If no specific product, give general inventory status
        in_stock = [f"{v['name']} ({v['stock']} units)" for k, v in INVENTORY_DATA.items() if v['stock'] > 0]
        response = f"Available products: {', '.join(in_stock)}"
    
    message = f"[INVENTORY AGENT] Checking stock for '{product_id or 'general'}'"
    message += f"\n[INVENTORY AGENT] → Response: {response}"
    
    return {
        "inventory_response": response,
        "agent_messages": [message]
    }


def fulfillment_agent(state: RetailState) -> dict:
    """
    Fulfillment Agent: Provides shipping/order status.
    Can read inventory_response to provide coordinated information.
    """
    order_id = state.get("order_id", "")
    
    # This agent can also read what inventory agent said (agent communication!)
    inventory_info = state.get("inventory_response", "")
    
    if order_id in ORDER_DATA:
        order = ORDER_DATA[order_id]
        response = f"Order {order_id}: {order['status'].upper()}"
        if order["status"] == "shipped":
            response += f" via {order['carrier']}, ETA: {order['eta']}"
        elif order["status"] == "delivered":
            response += f" - {order['eta']}"
        else:
            response += f" - Expected ship date: {order['eta']}"
    else:
        response = "No order found. Please provide a valid order ID (e.g., ORD-1001)"
    
    message = f"[FULFILLMENT AGENT] Checking order '{order_id or 'none provided'}'"
    
    # Demonstrate reading from another agent
    if inventory_info:
        message += f"\n[FULFILLMENT AGENT] → (Read from Inventory Agent: {inventory_info[:50]}...)"
    
    message += f"\n[FULFILLMENT AGENT] → Response: {response}"
    
    return {
        "fulfillment_response": response,
        "agent_messages": [message]
    }


def synthesizer_agent(state: RetailState) -> dict:
    """
    Synthesizer: Combines all agent responses into a final customer response.
    This demonstrates how an agent can read from multiple other agents.
    """
    inventory = state.get("inventory_response", "No inventory info requested")
    fulfillment = state.get("fulfillment_response", "No order info requested")
    
    # Build final response by combining agent outputs
    final = "📦 Here's what I found:\n\n"
    
    if "No inventory" not in inventory:
        final += f"**Inventory Status:**\n{inventory}\n\n"
    
    if "No order" not in fulfillment:
        final += f"**Order Status:**\n{fulfillment}\n\n"
    
    final += "Is there anything else I can help you with?"
    
    message = "[SYNTHESIZER] Combining responses from all agents"
    message += f"\n[SYNTHESIZER] → Generated final customer response"
    
    return {
        "final_response": final,
        "agent_messages": [message]
    }


# =============================================================================
# Build the Graph - Define how agents connect and communicate
# =============================================================================

def build_retail_agent_graph():
    """
    Builds the multi-agent workflow graph.
    
    Flow:
        coordinator → inventory → fulfillment → synthesizer → END
        
    All agents share state, which is how they communicate.
    """
    # Create the graph with our state schema
    workflow = StateGraph(RetailState)
    
    # Add agent nodes
    workflow.add_node("coordinator", coordinator_agent)
    workflow.add_node("inventory", inventory_agent)
    workflow.add_node("fulfillment", fulfillment_agent)
    workflow.add_node("synthesizer", synthesizer_agent)
    
    # Define the flow (edges between agents)
    workflow.set_entry_point("coordinator")
    workflow.add_edge("coordinator", "inventory")
    workflow.add_edge("inventory", "fulfillment")
    workflow.add_edge("fulfillment", "synthesizer")
    workflow.add_edge("synthesizer", END)
    
    return workflow.compile()


# =============================================================================
# Main - Demo the multi-agent communication
# =============================================================================

def run_query(query: str, product_id: str = "", order_id: str = ""):
    """Run a customer query through the multi-agent system"""
    
    print("=" * 70)
    print(f"🛍️  CUSTOMER QUERY: {query}")
    print("=" * 70)
    
    # Build and run the graph
    graph = build_retail_agent_graph()
    
    # Initial state
    initial_state = {
        "customer_query": query,
        "product_id": product_id,
        "order_id": order_id,
        "inventory_response": "",
        "fulfillment_response": "",
        "agent_messages": [],
        "final_response": ""
    }
    
    # Execute the graph
    result = graph.invoke(initial_state)
    
    # Show agent communication trace
    print("\n📡 AGENT COMMUNICATION LOG:")
    print("-" * 70)
    for msg in result["agent_messages"]:
        print(msg)
        print()
    
    # Show final response
    print("-" * 70)
    print("\n💬 FINAL RESPONSE TO CUSTOMER:")
    print(result["final_response"])
    
    return result


if __name__ == "__main__":
    # Demo 1: Order status inquiry
    print("\n" + "🔷" * 35)
    print("DEMO 1: Order Status Inquiry")
    print("🔷" * 35)
    run_query(
        query="Where is my order? When will it arrive?",
        order_id="ORD-1001"
    )
    
    # Demo 2: Stock check
    print("\n" + "🔷" * 35)
    print("DEMO 2: Stock Availability Check")
    print("🔷" * 35)
    run_query(
        query="Do you have the silk robe in stock?",
        product_id="SKU-001"
    )
    
    # Demo 3: Combined inquiry (both agents needed)
    print("\n" + "🔷" * 35)
    print("DEMO 3: Combined Inquiry")
    print("🔷" * 35)
    run_query(
        query="I want to check my order and see if you have more stock",
        product_id="SKU-003",
        order_id="ORD-1002"
    )
