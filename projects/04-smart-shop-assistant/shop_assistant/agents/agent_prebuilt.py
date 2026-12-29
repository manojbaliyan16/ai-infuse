"""The same agent, with LangChain running the loop for us."""

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_groq import ChatGroq

from shop_assistant.agents.agent import MAX_ROUNDS, SYSTEM, TOOLS

# ⑰ create_agent replaces run_tools and our loop
# Why this file: agent.py teaches how the loop works, this is the usual way to
# build it. TOOLS, SYSTEM and MAX_ROUNDS are reused from agent.py, and importing
# agent also loads GROQ_API_KEY. run_tools and the loop there are not used here.
prebuilt = create_agent(
    ChatGroq(model="openai/gpt-oss-120b"),
    tools=TOOLS,
    system_prompt=SYSTEM,
    middleware=[ModelCallLimitMiddleware(run_limit=MAX_ROUNDS, exit_behavior="end")],
)


# ⑱ Same inputs as our own agent: a question and the past chat
def agent(question, history=()):
    """Why: gives this version the same shape as agent.py, so the app can use
    either one. It returns only the text of the last message.
    """
    result = prebuilt.invoke(
        {"messages": [*history, {"role": "user", "content": question}]})
    return result["messages"][-1].text
