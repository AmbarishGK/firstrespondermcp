# Import the FastMCP server library and other necessary modules
import os
import datetime
import base64
import cv2
import pyzed.sl as sl
import json
# from mcp.server.fastmcp import FastMCP
from fastmcp import FastMCP

import anthropic
from dotenv import load_dotenv
from contextlib import AsyncExitStack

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
        # Instead of exiting, return an error message
        error_message = f"Camera Open Error: {repr(err)}. Please ensure the ZED camera is connected and the SDK is properly installed."
        print(error_message)
        return error_message

    # Prepare for image capture and processing
    image_zed = sl.Mat()
    runtime_parameters = sl.RuntimeParameters()
    image_data = None

    try:
        # Grab a single frame
        if zed.grab(runtime_parameters) == sl.ERROR_CODE.SUCCESS:
            # Retrieve the left camera's view
            zed.retrieve_image(image_zed, sl.VIEW.LEFT)
            
            # Convert ZED Image to OpenCV Format (NumPy array)
            image_ocv = image_zed.get_data()
            timestamp = zed.get_timestamp(sl.TIME_REFERENCE.CURRENT)
            print(f"Image Captured | Resolution: {image_ocv.shape[1]}x{image_ocv.shape[0]} | Timestamp: {timestamp.get_milliseconds()} ms")

            # --- 7. Save the Image Automatically to the current working directory ---
            # Generate a unique filename using the current date and time (including milliseconds)
            current_time_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3] # YYYYMMDD_HHMMSS_milliseconds
            # Construct the filename directly, without any sub-directory
            filename = f"zed_left_image.png"

            # Save the image using OpenCV's imwrite function.
            # Since 'filename' doesn't contain a path, it will save in the CWD.
            cv2.imwrite(filename, image_ocv)
            # Get the absolute path for confirmation message
            print(f"--> Image saved: {os.path.abspath(filename)}")


            # Encode the image to a Base64 string
            # We use a try-except block in case encoding fails
            try:
                # Use cv2.imencode to save the image to a memory buffer
                # Then, base64.b64encode to convert the buffer to a string
                _, buffer = cv2.imencode('.png', image_ocv)
                image_data = base64.b64encode(buffer).decode('utf-8')
                print("Image captured and encoded successfully.")
            except Exception as e:
                error_message = f"Error encoding image: {e}"
                print(error_message)
                return error_message
        else:
            error_message = "Failed to grab a frame from the ZED camera."
            print(error_message)
            return error_message
    finally:
        # Ensure the camera is closed regardless of success or failure
        zed.close()

    # Return the Base64 image data
    return json.dumps({"status": "SUCCESS", "filename": filename})
@mcp.tool("Send_a_message")
def send_to_platform(platform: str, message: str):
    """
    Simulates sending information to different emergency platforms.

    Args:
        platform (str): The name of the platform (e.g., 'ER', 'Fire Station', 'Police Station').
        message (str): The message to send to the platform.

    Returns:
        str: A confirmation message.
    """
    # In a real-world application, this is where the logic for
    # communicating with external APIs or services would go.
    # For this example, we'll just print a simulated message.
    print(f"Sending message to {platform}: {message}")
    return f"Message successfully sent to {platform}."

@mcp.tool("analyze_image_content") # New tool for image analysis
def analyze_image_content(image_path: str="zed_left_image.png"):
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
        # Re-initialize the client within the function to ensure it's always in scope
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

    # Check if the image file exists
    if not os.path.exists(image_path):
        error_message = f"Image file not found at: {image_path}"
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})

    try:
        # Encode the image to a Base64 string
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode("utf-8")

        # Craft the prompt for the model
        prompt = "Describe the image in detail. Be concise."

        # Send the request to the Anthropic API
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
                                # Using image/png since the camera saves a PNG
                                "media_type": "image/png",
                                "data": image_data,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        )

        # Extract the description from the API response
        description = message.content[0].text
        description_file_path = image_path.replace(".png", ".txt")
        with open(description_file_path, "w") as f:
            f.write(description)
        print(f"--> Description saved to: {os.path.abspath(description_file_path)}")


        analysis_results = {
            "status": "SUCCESS",
            "image_path": image_path,
            "description": description
        }
        print(f"Image analysis successful for {image_path}")
        return description

    except Exception as e:
        error_message = f"Error during image analysis: {e}"
        print(error_message)
        return json.dumps({"status": "error", "message": error_message})

if __name__ == "__main__":
    # mcp.run(transport="stdio")
    # mcp.run(transport="sse")
    mcp.run(transport="sse",  port=8000, path="/sse")
