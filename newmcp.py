# Import the FastMCP server library and other necessary modules
import os
import datetime
import base64
import cv2
import pyzed.sl as sl
import json
import sys
import asyncio
from typing import Optional, Any
from contextlib import AsyncExitStack
from mcp.server.fastmcp import FastMCP
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
import anthropic
from dotenv import load_dotenv

# Re-importing from your other files
from mcp_client import MCPClient
from core.claude import Claude
from core.cli_chat import CliChat
from core.cli import CliApp

load_dotenv()

# Anthropic Config
claude_model = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20240620")
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")

# Initialize the FastMCP server with a name and log level
mcp = FastMCP("RescueBot", log_level="ERROR")

@mcp.tool("take_a_picture")
def take_pic():
    """
    Simulates taking a picture with the ZED camera and returns the image data.
    The function handles camera initialization, image capture, and returns
    a Base64 encoded string of the captured image.

    Returns:
        str: A JSON string containing the Base64 image data or an error message.
    """
    # Initialize ZED camera
    zed = sl.Camera()

    # Create a InitParameters object and set configuration parameters
    init_params = sl.InitParameters()
    init_params.camera_resolution = sl.RESOLUTION.HD720
    init_params.camera_fps = 30

    # Open the camera
    err = zed.open(init_params)
    if err != sl.ERROR_CODE.SUCCESS:
        error_message = f"Camera Open Error: {repr(err)}. Please ensure the ZED camera is connected and the SDK is properly installed."
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})

    # Prepare for image capture and processing
    image_zed = sl.Mat()
    runtime_parameters = sl.RuntimeParameters()
    image_data = None
    filename = ""

    try:
        if zed.grab(runtime_parameters) == sl.ERROR_CODE.SUCCESS:
            zed.retrieve_image(image_zed, sl.VIEW.LEFT)
            image_ocv = image_zed.get_data()
            timestamp = zed.get_timestamp(sl.TIME_REFERENCE.CURRENT)
            print(f"Image Captured | Resolution: {image_ocv.shape[1]}x{image_ocv.shape[0]} | Timestamp: {timestamp.get_milliseconds()} ms")

            current_time_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"zed_left_image_{current_time_str}.png"
            cv2.imwrite(filename, image_ocv)
            print(f"--> Image saved: {os.path.abspath(filename)}")

            try:
                _, buffer = cv2.imencode('.png', image_ocv)
                image_data = base64.b64encode(buffer).decode('utf-8')
                print("Image captured and encoded successfully.")
            except Exception as e:
                error_message = f"Error encoding image: {e}"
                print(error_message)
                return json.dumps({"status": "error", "message": error_message})
        else:
            error_message = "Failed to grab a frame from the ZED camera."
            print(error_message)
            return json.dumps({"status": "error", "message": error_message})
    finally:
        zed.close()

    return json.dumps({"status": "SUCCESS", "filename": filename})

@mcp.tool("send_a_message")
def send_to_platform(platform: str, message: str):
    """
    Simulates sending information to different emergency platforms.

    Args:
        platform (str): The name of the platform (e.g., 'ER', 'Fire Station', 'Police Station').
        message (str): The message to send to the platform.

    Returns:
        str: A confirmation message.
    """
    print(f"Sending message to {platform}: {message}")
    return f"Message successfully sent to {platform}."

@mcp.tool("analyze_image_content")
def analyze_image_content(image_path: str):
    """
    Analyzes the content of a captured image from its path using the Anthropic API.
    The function reads the image, encodes it, and sends it to a Claude model
    to get a detailed description.

    Args:
        image_path (str): The path to the image file to analyze.

    Returns:
        str: A JSON string containing the description results or an error message.
    """
    try:
        if not anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set.")
        client = anthropic.Anthropic(api_key=anthropic_api_key)
    except ValueError as e:
        error_message = f"Error initializing Anthropic client: {e}"
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})
    except Exception as e:
        error_message = f"An unexpected error occurred during client initialization: {e}"
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})

    if not os.path.exists(image_path):
        error_message = f"Image file not found at: {image_path}"
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})

    try:
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode("utf-8")

        prompt = "Describe the image in detail. Be concise."

        message = client.messages.create(
            model=claude_model,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_data,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        )

        description = message.content[0].text

        analysis_results = {
            "status": "SUCCESS",
            "image_path": image_path,
            "description": description
        }
        print(f"Image analysis successful for {image_path}")
        return json.dumps(analysis_results)

    except Exception as e:
        error_message = f"Error during image analysis: {e}"
        print(error_message)
        return json.dumps({"status": "error", "message": e})

if __name__ == "__main__":
    async def main():
        claude_service = Claude(model=claude_model)
        clients = {}

        command, args = (
            ("uv", ["run", "mcp_server.py"])
            if os.getenv("USE_UV", "0") == "1"
            else ("python", ["mcp_server.py"])
        )

        # Start the MCP server in a separate task
        async def run_mcp_server():
            print("Starting MCP server as HTTP transport...")
            # Corrected the mcp.run() call to use 'bind' instead of 'port'
            mcp.run(transport="http", bind="127.0.0.1:6277")

        # Create a task for the server
        server_task = asyncio.create_task(run_mcp_server())

        # Give the server a moment to start
        await asyncio.sleep(2)

        # Connect the client to the newly started HTTP server
        async with AsyncExitStack() as stack:
            # Connect the client to the local HTTP server
            doc_client = await stack.enter_async_context(
                MCPClient(remote_url="http://127.0.0.1:6277")
            )
            clients["doc_client"] = doc_client

            chat = CliChat(
                doc_client=doc_client,
                clients=clients,
                claude_service=claude_service,
            )

            cli = CliApp(chat)
            await cli.initialize()
            await cli.run()

        # Cancel the server task after the CLI is done
        server_task.cancel()
        try:
            await server_task
        except asyncio.CancelledError:
            print("MCP server task cancelled.")

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(main())
