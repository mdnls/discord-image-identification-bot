import discord
import aiohttp
import base64
import json
import io
import re
import os

# --- Placeholder Variables ---
# Replace these with your actual keys and prompt

DISCORD_BOT_TOKEN = os.getenv('TELEGRAM_KEY')
GEMINI_API_KEY = os.getenv('GEMINI_KEY')

# This is the prompt you'll use to instruct the AI.
# It's specifically designed to ask for a single emoji as output.
CLASSIFICATION_PROMPT = """
Analyze the image provided. Based on the main subject or activity in the image,
use the given examples to choose an emoji to describe the image. You should only
return an emoji from the following list of prompts, and if you don't find a match,
you can return the default emoji at the end of the list. Do not include any other
text, explanation, or punctuation.

- Whenever the image contains a person with curly hair, glasses, and a mustache: ✅
- If the image does not contain a person with curly hair: ❌
"""
# --- End of Placeholders ---

# Set up Discord client with necessary intents
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True  # Make sure this is enabled in your Discord Dev Portal
client = discord.Client(intents=intents)

# Gemini API endpoint
GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={GEMINI_API_KEY}"

def is_single_emoji(s):
    """
    Checks if a string is a single emoji.
    This is a simplified check; a more robust regex might be needed
    for all Unicode emoji variations.
    """
    if len(s) > 4: # Most single emojis are 1-4 chars in UTF-8
        return False
    
    # Simple regex to check for common emoji patterns
    # This is not exhaustive but covers most cases.
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # Emoticons
        "\U0001F300-\U0001F5FF"  # Symbols & Pictographs
        "\U0001F680-\U0001F6FF"  # Transport & Map Symbols
        "\U0001F700-\U0001F77F"  # Alchemical Symbols
        "\U0001F780-\U0001F7FF"  # Geometric Shapes Extended
        "\U0001F800-\U0001F8FF"  # Supplemental Arrows-C
        "\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
        "\U0001FA00-\U0001FA6F"  # Chess Symbols
        "\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
        "\U00002702-\U000027B0"  # Dingbats
        "\U000024C2-\U0001F251" 
        "]+",
        flags=re.UNICODE,
    )
    return re.fullmatch(emoji_pattern, s) is not None

async def analyze_image_with_ai(image_url: str) -> str:
    """
    Fetches an image, sends it to the Gemini API, and returns the text response.
    """
    try:
        async with aiohttp.ClientSession() as session:
            # 1. Fetch the image data from the URL
            async with session.get(image_url) as image_response:
                if not image_response.ok:
                    print(f"Error fetching image: {image_response.status}")
                    return "❓"
                
                image_bytes = await image_response.read()
                image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                mime_type = image_response.headers.get('Content-Type', 'image/jpeg')

            # 2. Construct the Gemini API payload
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": CLASSIFICATION_PROMPT},
                            {
                                "inlineData": {
                                    "mimeType": mime_type,
                                    "data": image_base64
                                }
                            }
                        ]
                    }
                ]
            }

            # 3. Call the Gemini API
            async with session.post(GEMINI_API_URL, json=payload) as api_response:
                if not api_response.ok:
                    print(f"Error from Gemini API: {api_response.status}")
                    print(await api_response.text())
                    return "❓"

                result = await api_response.json()
                
                # 4. Extract and return the text response
                text_response = result.get("candidates", [{}])[0] \
                                      .get("content", {}) \
                                      .get("parts", [{}])[0] \
                                      .get("text", "❓")
                
                return text_response.strip()

    except Exception as e:
        print(f"An error occurred during analysis: {e}")
        return "❓"

@client.event
async def on_ready():
    """Event handler for when the bot logs in."""
    print(f'Logged in as {client.user} (ID: {client.user.id})')
    print('------')

@client.event
async def on_message(message: discord.Message):
    """Event handler for when a message is sent."""
    # Ignore messages from the bot itself
    if message.author == client.user:
        return

    # Check if the message has any image attachments
    if message.attachments:
        for attachment in message.attachments:
            # Check if the attachment is an image
            if attachment.content_type and attachment.content_type.startswith('image/'):
                print(f"Image detected from {message.author}: {attachment.url}")
                
                # Show the bot is "thinking" by adding a temporary reaction
                thinking_emoji = '🤔'
                try:
                    await message.add_reaction(thinking_emoji)
                except Exception as e:
                    print(f"Could not add thinking reaction: {e}")

                # Send to AI for analysis
                ai_result = await analyze_image_with_ai(attachment.url)
                
                # Remove the "thinking" reaction
                try:
                    await message.remove_reaction(thinking_emoji, client.user)
                except Exception as e:
                    print(f"Could not remove thinking reaction: {e}")

                # Add the final reaction
                if is_single_emoji(ai_result):
                    print(f"AI result is a valid emoji: {ai_result}")
                    await message.add_reaction(ai_result)
                else:
                    print(f"AI result is not an emoji, defaulting: {ai_result}")
                    await message.add_reaction('❓')
                
                # Only process the first image found
                break

def main():
    """Main function to run the bot."""
    if DISCORD_BOT_TOKEN == "YOUR_DISCORD_BOT_TOKEN_HERE" or \
       GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
        print("="*50)
        print("ERROR: Please update the placeholder variables")
        print("DISCORD_BOT_TOKEN and GEMINI_API_KEY in the script.")
        print("="*50)
        return

    try:
        client.run(DISCORD_BOT_TOKEN)
    except discord.errors.LoginFailure:
        print("="*50)
        print("ERROR: Invalid Discord Bot Token.")
        print("Please check your DISCORD_BOT_TOKEN variable.")
        print("="*50)
    except Exception as e:
        print(f"An error occurred while running the bot: {e}")

if __name__ == "__main__":
    main()
