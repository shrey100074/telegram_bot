import nest_asyncio
nest_asyncio.apply()
import certifi
import httpx
from telegram.request import HTTPRequest

import logging
import os
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, Location
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

# --- Configuration ---
# IMPORTANT: Replace this with your own bot token from BotFather
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8213453474:AAHggidBdDK7oP7JRtM0plwt9r-uid1WjF8")

# Enable logging to see errors and bot activity
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Conversation States ---
# We define states for our conversation handler to track where the user is in the reporting process.
GET_DESCRIPTION, GET_MEDIA, GET_LOCATION = range(3)

# --- Bot Helper Functions & Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Starts the conversation when the user sends /start or /report.
    Asks the user for a description of the issue.
    """
    user = update.message.from_user
    logger.info(f"User {user.first_name} (ID: {user.id}) started a new report.")
    
    # Initialize a dictionary to store the report data for this specific user.
    # The user.id is the unique token you requested.
    context.user_data['report_data'] = {'user_id': user.id, 'username': user.username}

    await update.message.reply_text(
        "Hi! Welcome to the Civic Issue Reporter Bot.\n\n"
        "Let's start a new report. Please describe the issue you want to report. "
        "For example: 'Large pothole on the main road' or 'Streetlight not working near the park'.\n\n"
        "Send /cancel at any time to stop."
    )
    return GET_DESCRIPTION


async def get_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Stores the text description and asks for a photo or video.
    """
    user = update.message.from_user
    description = update.message.text
    context.user_data['report_data']['description'] = description
    
    logger.info(f"Description from {user.first_name}: {description}")

    await update.message.reply_text(
        "Thank you. Now, please send a photo or a video of the issue. "
        "This helps us understand the situation better.\n\n"
        "If you don't have one, you can send /skip."
    )
    return GET_MEDIA


async def get_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Stores the photo or video file ID and asks for the location.
    """
    user = update.message.from_user
    message = update.message

    # We can get a photo or a video. We'll store the file_id which can be used to download the file later.
    if message.photo:
        # message.photo is a list of different sizes, we take the largest one.
        file_id = message.photo[-1].file_id
        media_type = 'photo'
    elif message.video:
        file_id = message.video.file_id
        media_type = 'video'
    else:
        await update.message.reply_text("That doesn't look like a photo or video. Please try again or send /skip.")
        return GET_MEDIA

    context.user_data['report_data']['media_type'] = media_type
    context.user_data['report_data']['file_id'] = file_id
    logger.info(f"Received {media_type} with file_id: {file_id} from {user.first_name}.")
    
    # Create a custom keyboard with a "Send my current location" button
    location_keyboard = [[{"text": "📍 Send my current location", "request_location": True}]]
    reply_markup = ReplyKeyboardMarkup(location_keyboard, resize_keyboard=True, one_time_keyboard=True)

    await update.message.reply_text(
        "Great! Lastly, please share the location of the issue.\n\n"
        "You can use the button below to send your current location, or you can "
        "manually attach a location using the 'paperclip' icon in Telegram.",
        reply_markup=reply_markup,
    )
    return GET_LOCATION

async def skip_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Skips the media submission step and asks for location.
    """
    user = update.message.from_user
    logger.info(f"User {user.first_name} skipped media submission.")

    context.user_data['report_data']['media_type'] = 'skipped'
    context.user_data['report_data']['file_id'] = None

    location_keyboard = [[{"text": "📍 Send my current location", "request_location": True}]]
    reply_markup = ReplyKeyboardMarkup(location_keyboard, resize_keyboard=True, one_time_keyboard=True)
    
    await update.message.reply_text(
        "No problem. Now, please share the location of the issue.\n\n"
        "You can use the button below or manually attach a location.",
        reply_markup=reply_markup,
    )

    return GET_LOCATION

async def get_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Stores the location and ends the conversation, summarizing the report.
    """
    user = update.message.from_user
    user_location: Location = update.message.location
    
    context.user_data['report_data']['location'] = {
        'latitude': user_location.latitude,
        'longitude': user_location.longitude
    }
    
    logger.info(
        f"Location from {user.first_name}: {user_location.latitude}, {user_location.longitude}"
    )

    # --- FINAL STEP: Process and store the data ---
    final_report = context.user_data['report_data']
    
    # For now, we just print it. In a real application, you would save this to a database.
    # For example: save_to_database(final_report)
    print("\n--- NEW CIVIC ISSUE REPORT ---")
    print(f"User ID: {final_report.get('user_id')}")
    print(f"Username: @{final_report.get('username', 'N/A')}")
    print(f"Description: {final_report.get('description')}")
    print(f"Media Type: {final_report.get('media_type')}")
    print(f"File ID: {final_report.get('file_id')}")
    print(f"Location: {final_report.get('location')}")
    print("---------------------------------\n")

    await update.message.reply_text(
        "Thank you for your submission! Your report has been received and will be processed.\n\n"
        "Here is a summary of your report:\n"
        f"Description: {final_report.get('description')}\n"
        f"Media Submitted: {'Yes' if final_report.get('file_id') else 'No'}\n"
        f"Location: Shared\n\n"
        "To submit another report, send /start.",
        reply_markup=ReplyKeyboardRemove(),
    )
    
    # Clean up user_data for the next conversation
    context.user_data.clear()

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Cancels and ends the conversation.
    """
    user = update.message.from_user
    logger.info(f"User {user.first_name} canceled the conversation.")
    
    # Clean up any stored data
    if 'report_data' in context.user_data:
        context.user_data.clear()
        
    await update.message.reply_text(
        "Report canceled. If you change your mind, you can start a new report anytime by sending /start.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


def main() -> None:
    """Run the bot."""
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("ERROR: Please replace 'YOUR_TELEGRAM_BOT_TOKEN' with your actual bot token.")
        return
        
    # --- SSL Certificate FIX ---
    # 1. Create a http client that uses the certifi package to verify SSL certificates.
    http_client = httpx.AsyncClient(verify=certifi.where())
    
    # 2. Create a custom request object with the custom http client.
    custom_request = HTTPRequest(http_version="1.1", connection_pool_size=10)


    # 3. Pass the custom request object to the Application builder.
    application = Application.builder().token(BOT_TOKEN).request(custom_request).build()

    # Add conversation handler with the states GET_DESCRIPTION, GET_MEDIA, GET_LOCATION
    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CommandHandler("report", start)
        ],
        states={
            GET_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_description)
            ],
            GET_MEDIA: [
                MessageHandler(filters.PHOTO | filters.VIDEO, get_media),
                CommandHandler("skip", skip_media),
            ],
            GET_LOCATION: [
                MessageHandler(filters.LOCATION, get_location)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    application.add_handler(conv_handler)

    print("Bot is running... Press Ctrl-C to stop.")
    application.run_polling()


if __name__ == "__main__":
    main()
