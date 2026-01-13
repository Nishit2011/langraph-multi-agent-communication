"""
Retail Multi-Agent System Demo (Self-Contained)
================================================
Demonstrates agent-to-agent communication patterns in a retail context.

This version runs without external dependencies for demo purposes.
The patterns shown here map directly to LangGraph concepts:
- State dict → LangGraph State
- Agent functions → LangGraph Nodes  
- run_graph() → LangGraph's graph.invoke()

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

from typing import TypedDict, Any
from dataclasses import dataclass, field


# =============================================================================
# State Definition - Shared state that agents read/write to communicate
# =============================================================================

@dataclass
class RetailState:
    """
    Shared state for agent communication.
    
    THIS IS THE KEY CONCEPT: Agents communicate by reading/writing to shared state.
    In LangGraph, this would be a TypedDict passed through the graph.
    """
    # Input from customer
    customer_query: str = ""
    product_id: str = ""
    order_id: str = ""
    
    # Agent responses - THIS IS HOW AGENTS "TALK" TO EACH OTHER
    inventory_response: str = ""
    fulfillment_response: str = ""
    
    # Message history to track agent interactions
    agent_messages: list = field(default_factory=list)
    
    # Final response to customer
    final_response: str = ""
    
    def to_dict(self) -> dict:
        return {
            "customer_query": self.customer_query,
            "product_id": self.product_id,
            "order_id": self.order_id,
            "inventory_response": self.inventory_response,
            "fulfillment_response": self.fulfillment_response,
            "agent_messages": self.agent_messages,
            "final_response": self.final_response,
        }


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
# Agent Definitions - Each agent is a function that reads/modifies state
# =============================================================================

def coordinator_agent(state: RetailState) -> RetailState:
    """
    Coordinator Agent: Parses the query and decides what info is needed.
    
    In LangGraph: This would be a node that could use conditional edges
    to route to different agents based on intent.
    """
    query = state.customer_query.lower()
    
    # Simple intent detection
    needs_inventory = any(word in query for word in ["stock", "available", "have", "inventory"])
    needs_fulfillment = any(word in query for word in ["order", "shipping", "delivery", "where", "status"])
    
    message = f"[COORDINATOR] Received query: '{state.customer_query}'"
    message += f"\n[COORDINATOR] → Routing to: "
    
    routes = []
    if needs_inventory:
        routes.append("Inventory Agent")
    if needs_fulfillment:
        routes.append("Fulfillment Agent")
    if not routes:
        routes = ["Both agents (general inquiry)"]
    
    message += ", ".join(routes)
    
    # Update state (agent writes to shared state)
    state.agent_messages.append(message)
    return state


def inventory_agent(state: RetailState) -> RetailState:
    """
    Inventory Agent: Checks product availability.
    
    KEY COMMUNICATION PATTERN:
    - Reads: product_id from state
    - Writes: inventory_response to state (other agents can read this!)
    """
    product_id = state.product_id
    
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
    
    # Write to shared state - THIS IS THE COMMUNICATION!
    state.inventory_response = response
    state.agent_messages.append(message)
    return state


def fulfillment_agent(state: RetailState) -> RetailState:
    """
    Fulfillment Agent: Provides shipping/order status.
    
    KEY COMMUNICATION PATTERN:
    - Reads: order_id from state
    - Reads: inventory_response (from Inventory Agent!) <- AGENT-TO-AGENT COMMUNICATION
    - Writes: fulfillment_response to state
    """
    order_id = state.order_id
    
    # ⭐ THIS AGENT CAN READ WHAT INVENTORY AGENT WROTE! ⭐
    inventory_info = state.inventory_response
    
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
        message += f"\n[FULFILLMENT AGENT] → (Read from Inventory: '{inventory_info[:50]}...')"
    
    message += f"\n[FULFILLMENT AGENT] → Response: {response}"
    
    # Write to shared state
    state.fulfillment_response = response
    state.agent_messages.append(message)
    return state


def synthesizer_agent(state: RetailState) -> RetailState:
    """
    Synthesizer: Combines all agent responses into a final customer response.
    
    KEY COMMUNICATION PATTERN:
    - Reads: inventory_response (from Inventory Agent)
    - Reads: fulfillment_response (from Fulfillment Agent)
    - Writes: final_response
    
    This demonstrates how an agent can aggregate outputs from multiple agents.
    """
    # ⭐ READ FROM MULTIPLE AGENTS ⭐
    inventory = state.inventory_response or "No inventory info requested"
    fulfillment = state.fulfillment_response or "No order info requested"
    
    # Build final response by combining agent outputs
    final = "📦 Here's what I found:\n\n"
    
    if "No inventory" not in inventory:
        final += f"**Inventory Status:**\n{inventory}\n\n"
    
    if "No order" not in fulfillment:
        final += f"**Order Status:**\n{fulfillment}\n\n"
    
    final += "Is there anything else I can help you with?"
    
    message = "[SYNTHESIZER] Combining responses from all agents"
    message += f"\n[SYNTHESIZER] → Generated final customer response"
    
    state.final_response = final
    state.agent_messages.append(message)
    return state


# =============================================================================
# Graph Execution - Simulates LangGraph's workflow
# =============================================================================

def run_graph(initial_state: RetailState) -> RetailState:
    """
    Executes the agent workflow in sequence.
    
    In LangGraph, this would be:
        workflow = StateGraph(RetailState)
        workflow.add_node("coordinator", coordinator_agent)
        workflow.add_node("inventory", inventory_agent)
        workflow.add_node("fulfillment", fulfillment_agent)
        workflow.add_node("synthesizer", synthesizer_agent)
        workflow.add_edge("coordinator", "inventory")
        workflow.add_edge("inventory", "fulfillment")
        workflow.add_edge("fulfillment", "synthesizer")
        graph = workflow.compile()
        result = graph.invoke(initial_state)
    """
    # Define the agent sequence (equivalent to LangGraph edges)
    agents = [
        coordinator_agent,
        inventory_agent,
        fulfillment_agent,
        synthesizer_agent,
    ]
    
    # Execute each agent in sequence, passing state through
    state = initial_state
    for agent in agents:
        state = agent(state)
    
    return state


# =============================================================================
# Main - Demo the multi-agent communication
# =============================================================================

def run_query(query: str, product_id: str = "", order_id: str = ""):
    """Run a customer query through the multi-agent system"""
    
    print("=" * 70)
    print(f"🛍️  CUSTOMER QUERY: {query}")
    if product_id:
        print(f"    Product ID: {product_id}")
    if order_id:
        print(f"    Order ID: {order_id}")
    print("=" * 70)
    
    # Initial state
    initial_state = RetailState(
        customer_query=query,
        product_id=product_id,
        order_id=order_id,
    )
    
    # Execute the graph
    result = run_graph(initial_state)
    
    # Show agent communication trace
    print("\n📡 AGENT COMMUNICATION LOG:")
    print("-" * 70)
    for msg in result.agent_messages:
        print(msg)
        print()
    
    # Show final response
    print("-" * 70)
    print("\n💬 FINAL RESPONSE TO CUSTOMER:")
    print(result.final_response)
    
    return result


def main():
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
    print("DEMO 3: Combined Inquiry (Both Agents)")
    print("🔷" * 35)
    run_query(
        query="I want to check my order and see if you have more stock",
        product_id="SKU-003",
        order_id="ORD-1002"
    )
    
    # Demo 4: Out of stock scenario
    print("\n" + "🔷" * 35)
    print("DEMO 4: Out of Stock Product")
    print("🔷" * 35)
    run_query(
        query="Is the lace bralette available?",
        product_id="SKU-002"
    )


if __name__ == "__main__":
    main()
