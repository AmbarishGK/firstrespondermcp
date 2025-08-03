# RescueBot: A ZED Camera and Anthropic Claude-powered MCP Server
This project demonstrates a Multi-Client Protocol (MCP) server that integrates a ZED camera for image capture and the Anthropic Claude model for image analysis. The application is run via a command-line interface (CLI) that communicates with the server over an HTTP connection.

## Prerequisites
- A ZED camera with the ZED SDK installed.
- Python 3.10 or higher.
- A virtual environment with the following dependencies installed:
    - mcp
    - anthropic
    - python-dotenv
    - uv (or a similar dependency manager)
    - opencv-python
    - pyzed
    - vapi
- An Anthropic API Key.

- ngrok (optional, for exposing the server to the internet).

## Setup
Environment Variables: Create a .env file in the root directory of your project and add your Anthropic API key.

ANTHROPIC_API_KEY=YOUR_ANTHROPIC_API_KEY

Code Structure: The entire application logic is contained within the mcp_server.py file. This includes the MCP server definition, the tools (take_a_picture, send_a_message, analyze_image_content), and the main function that runs both the server and the CLI.

### Key Features
`take_a_picture` Tool: Captures an image from the ZED camera, saves it locally as a timestamped .png file, and returns the filename.

`analyze_image_content` Tool: Takes an image file path as input, sends the image to the Anthropic Claude model, and gets a detailed description. This description is saved to a local .txt file with the same base filename as the image.

`send_a_message` Tool: A placeholder tool to simulate sending a message to an emergency platform.

HTTP Transport: The MCP server runs on an HTTP transport, making it accessible over a network.

CLI Chat: A command-line interface is included for easy interaction and testing of the server's tools.

## How to Run
Start the Application: In your terminal, navigate to the project directory and run the mcp_server.py file.
```
uv run mcp_server.py
```
This command starts the MCP server on http://127.0.0.1:6277 and launches the CLI chat application.

Expose the Server (Optional): To make the server publicly accessible, open a second terminal window and use ngrok.

```
ngrok http 6277
```

```ngrok` will provide a public URL that tunnels to your local server.


### Usage in the CLI
From the running CLI, you can now interact with the tools. For example, to take a picture, you would use a command that triggers the take_a_picture tool. To analyze an image, you would first call the take_a_picture tool to get a filename, and then pass that filename to the analyze_image_content tool.
