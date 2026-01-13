# Retail Multi-Agent System Demo

A simple demonstration of **agent-to-agent communication** using LangGraph in a retail context.

## 🎯 Purpose

This app demonstrates the core concept of how agents communicate with each other through **shared state**. It's intentionally simple to focus on the communication pattern, not business logic.

## 🏗️ Architecture

```
    Customer Query
         │
         ▼
    ┌─────────────┐
    │ Coordinator │ ◄── Parses intent, routes request
    │    Agent    │
    └─────────────┘
         │
         ▼
    ┌─────────────┐
    │  Inventory  │ ◄── Checks stock, writes to shared state
    │    Agent    │
    └─────────────┘
         │
         ▼
    ┌─────────────┐
    │ Fulfillment │ ◄── Reads inventory state, adds shipping info
    │    Agent    │
    └─────────────┘
         │
         ▼
    ┌─────────────┐
    │ Synthesizer │ ◄── Reads all agent outputs, creates response
    │    Agent    │
    └─────────────┘
         │
         ▼
    Final Customer Response
```

## 💬 How Agents Communicate

Agents communicate through **shared state** (the `RetailState` TypedDict):

```python
class RetailState(TypedDict):
    customer_query: str
    product_id: str
    order_id: str
    
    # Agent responses - THIS IS THE COMMUNICATION CHANNEL
    inventory_response: str      # Inventory agent writes here
    fulfillment_response: str    # Fulfillment agent writes here
    
    # Message trace
    agent_messages: list[str]    # All agents append their logs
    
    final_response: str
```

**Key Pattern:**
1. Agent A writes to `inventory_response`
2. Agent B reads from `inventory_response` and writes to `fulfillment_response`
3. Synthesizer reads from both and creates final output

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the demo (no API key needed - uses mock data)
python multi_agent_retail.py
```

## 📋 Sample Output

```
======================================================================
🛍️  CUSTOMER QUERY: Where is my order? When will it arrive?
======================================================================

📡 AGENT COMMUNICATION LOG:
----------------------------------------------------------------------
[COORDINATOR] Received query: 'Where is my order?'
[COORDINATOR] → Routing to: Fulfillment Agent

[INVENTORY AGENT] Checking stock for 'general'
[INVENTORY AGENT] → Response: Available products: Silk Robe (45 units)...

[FULFILLMENT AGENT] Checking order 'ORD-1001'
[FULFILLMENT AGENT] → (Read from Inventory Agent: ✓ 'Silk Robe' is IN STOCK...)
[FULFILLMENT AGENT] → Response: Order ORD-1001: SHIPPED via UPS, ETA: Jan 15

[SYNTHESIZER] Combining responses from all agents
[SYNTHESIZER] → Generated final customer response

----------------------------------------------------------------------

💬 FINAL RESPONSE TO CUSTOMER:
📦 Here's what I found:

**Order Status:**
Order ORD-1001: SHIPPED via UPS, ETA: Jan 15

Is there anything else I can help you with?
```

## 🔑 Key Learning Points

1. **State as Communication** - Agents don't call each other directly; they read/write shared state
2. **Sequential Flow** - LangGraph edges define the order of agent execution
3. **Accumulating Context** - Each agent adds to the shared knowledge
4. **Synthesis Pattern** - A final agent combines all outputs

## 🔄 Next Steps

Once you understand this pattern, you can extend it:

- Add **conditional routing** (coordinator decides which agents to call)
- Add **LLM-powered agents** (replace mock logic with actual LLM calls)
- Add **tool calling** (agents can call external APIs)
- Add **human-in-the-loop** (pause for approval)

## 📁 Files

```
retail_multi_agent/
├── multi_agent_retail.py   # Main app with all agents
├── requirements.txt        # Dependencies
└── README.md              # This file
```
