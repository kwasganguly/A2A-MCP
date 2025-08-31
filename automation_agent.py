import asyncio
from dotenv import load_dotenv
from google.genai import types
from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService # Optional
import asyncio
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset, StdioServerParameters

# Assume InMemorySessionService, InMemoryArtifactService, Runner, types are imported correctly

# Load environment variables from .env file in the parent directory
load_dotenv('.env')

async def get_toolset_async():
    print("Attempting to connect to Puppeteer MCP server...")
    toolset = McpToolset(
        connection_params=StdioServerParameters(
            command='npx',
            args=["-y", "@hisma/server-puppeteer"]
        )
    )
    print("McpToolset created successfully.")
    return toolset


async def get_agent_async():
    toolset = await get_toolset_async()
    root_agent = LlmAgent(
        model='gemini-2.0-flash',
        name='web_search_assistant',
        instruction=(
            "You are a web automation assistant. Use browser tools to navigate pages, click, and extract data. "
            "Always try to solve user queries by using the tools instead of answering directly. "
            "If the user asks for news or information from a website, open that site and extract the relevant parts."
        ),
        tools=[toolset]
    )
    return root_agent


# import nest_asyncio
# nest_asyncio.apply()

async def async_main():
    session_service = InMemorySessionService()
    artifacts_service = InMemoryArtifactService()  # Optional

    session = await session_service.create_session(  # <-- await here
        state={}, app_name='mcp_web_search_app', user_id='web_search'
    )

    query = (
        "Go to [https://news.google.com](https://news.google.com) and extract the top 5 headlines from the homepage. "
        "Use your browser automation tools to navigate and extract the text."
    )
    print(f"User Query: '{query}'")
    content = types.Content(role='user', parts=[types.Part(text=query)])
    root_agent = await get_agent_async()

    runner = Runner(
        app_name='mcp_web_search_app',
        agent=root_agent,
        artifact_service=artifacts_service,
        session_service=session_service,
    )

    print("Running agent...")
    events_async = runner.run_async(
        session_id=session.id, user_id=session.user_id, new_message=content
    )

    async for event in events_async:
        print(f"Event received: {event}")

    print("Cleanup complete.")

if __name__ == '__main__':
    try:
        asyncio.run(async_main())
    except Exception as e:
        print(f"An error occurred: {e}")