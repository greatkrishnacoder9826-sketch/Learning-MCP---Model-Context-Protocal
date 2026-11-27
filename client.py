import asyncio
import json
import os

from dotenv import load_dotenv
from groq import Groq
from mcp import Client


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
llm_client = Groq(api_key=api_key)


def convert_mcp_tools(mcp_tools):
    """Convert MCP tool definitions into Groq tool definitions."""

    groq_tools = []

    for tool in mcp_tools:
        schema = getattr(tool, "inputSchema", None)

        if schema is None:
            schema = getattr(tool, "input_schema", None)

        if schema is None:
            schema = {
                "type": "object",
                "properties": {},
            }

        groq_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": (
                    getattr(tool, "description", None)
                    or f"Execute the MCP tool named {tool.name}"
                ),
                "parameters": schema,
            },
        })

    return groq_tools


async def main():
    async with Client("http://localhost:8000/mcp") as mcp_client:

        # Step 1: Discover tools from the MCP server
        discovered = await mcp_client.list_tools()
        available_tools = discovered.tools

        groq_tools = convert_mcp_tools(available_tools)

        print("Available MCP tools:")
        for tool in available_tools:
            print("-", tool.name)

        # Step 2: Get a request from the user
        user_input = input("\nYou: ")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful AI assistant. "
                    "Understand the user's request and use available "
                    "tools when necessary. Explain results in simple Hinglish."
                ),
            },
            {
                "role": "user",
                "content": user_input,
            },
        ]

        # Step 3: Let the LLM decide whether to call a tool
        for _ in range(5):
            response = llm_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                tools=groq_tools,
                tool_choice="auto",
            )

            message = response.choices[0].message

            messages.append(message.model_dump(exclude_none=True))

            # No tool call: show the final AI response
            if not message.tool_calls:
                print("\nAI:", message.content)
                break

            # Step 4: Execute the tools selected by the LLM
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(
                    tool_call.function.arguments
                )

                print(f"\nCalling MCP tool: {tool_name}")
                print("Arguments:", arguments)

                result = await mcp_client.call_tool(
                    tool_name,
                    arguments,
                )

                output = result.structured_content

                if output is None:
                    output = [
                        item.model_dump(exclude_none=True)
                        for item in result.content
                    ]

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(
                        output,
                        ensure_ascii=False,
                        default=str,
                    ),
                })

        else:
            print("\nAI stopped after the maximum number of rounds.")


if __name__ == "__main__":
    asyncio.run(main())
