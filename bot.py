import os
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from classifier import ai_classifier
from report_generator import generate_report
from config import get_department_for_issue

# Load environment variables from.env file
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEOAPIFY_API_KEY = os.getenv("GEOAPIFY_API_KEY")

# Define states for conversation
PHONE, USERNAME, TITLE, MEDIA, LOCATION = range(5)

# In-memory storage for user data (for demo purposes)
user_database = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Starts the conversation and asks for the user's phone number."""
    contact_keyboard = KeyboardButton(text="Share Phone Number", request_contact=True)
    custom_keyboard = [[contact_keyboard]]
    reply_markup = ReplyKeyboardMarkup(custom_keyboard, one_time_keyboard=True)
   
    await update.message.reply_text(
        "Welcome to the Civic Issue Reporter Bot!\n\n"
        "To begin, please verify your identity by sharing your phone number.",
        reply_markup=reply_markup,
    )
    return PHONE

async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stores the phone number and asks for a username."""
    contact = update.message.contact
    phone_number = contact.phone_number
    context.user_data['phone_number'] = phone_number

    # Check if user exists, otherwise create a new entry
    if phone_number not in user_database:
        user_database[phone_number] = {}
        await update.message.reply_text(
            "Thank you! Your phone number has been verified.\n"
            "Please choose a unique username for your reports.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return USERNAME
    else:
        context.user_data['username'] = user_database[phone_number].get('username', 'N/A')
        await update.message.reply_text(
            f"Welcome back, {context.user_data['username']}! Let's report a new issue.\n\n"
            "What is the title of the issue? (e.g., 'Large pothole on Main Street')",
            reply_markup=ReplyKeyboardRemove(),
        )
        return TITLE

async def get_username(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stores the username and asks for the issue title."""
    username = update.message.text
    phone_number = context.user_data['phone_number']
   
    # Simple check for username uniqueness (for demo)
    for user in user_database.values():
        if user.get('username') == username:
            await update.message.reply_text("This username is already taken. Please choose another one.")
            return USERNAME
           
    context.user_data['username'] = username
    user_database[phone_number]['username'] = username
   
    await update.message.reply_text(
        f"Great, your username is set to '{username}'.\n\n"
        "Now, what is the title of the issue you want to report?",
    )
    return TITLE

async def get_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stores the title and asks for a photo or video."""
    context.user_data['title'] = update.message.text
    await update.message.reply_text(
        "Thank you. Please send a single photo or a short video of the issue."
    )
    return MEDIA

async def get_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stores the photo/video and asks for the location."""
    # Handle photo [6]
    if update.message.photo:
        file_id = update.message.photo[-1].file_id
        file_type = 'photo'
    # Handle video [16, 17]
    elif update.message.video:
        file_id = update.message.video.file_id
        file_type = 'video'
    else:
        await update.message.reply_text("Unsupported file type. Please send a photo or video.")
        return MEDIA

    new_file = await context.bot.get_file(file_id)
    file_path = f"{file_id}.jpg" # Save as jpg for simplicity
    await new_file.download_to_drive(file_path)
   
    context.user_data['photo_path'] = file_path
    context.user_data['file_type'] = file_type

    location_keyboard = KeyboardButton(text="Share Location", request_location=True)
    custom_keyboard = [[location_keyboard]]
    reply_markup = ReplyKeyboardMarkup(custom_keyboard, one_time_keyboard=True)
   
    await update.message.reply_text(
        "Media received. Now, please share the exact location of the issue.",
        reply_markup=reply_markup,
    )
    return LOCATION

async def get_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Stores location, processes all data, generates report, and ends conversation."""
    location = update.message.location
    context.user_data['location'] = location
   
    await update.message.reply_text(
        "Thank you! All information received. "
        "I am now analyzing the image and generating the report...",
        reply_markup=ReplyKeyboardRemove(),
    )

    # AI Classification Step
    issue_label = ai_classifier.classify_image(context.user_data['photo_path'])
    department = get_department_for_issue(issue_label)
    context.user_data['department'] = department

    # Report Generation Step
    report_file = generate_report(context.user_data, GEOAPIFY_API_KEY)

    # Send the report to the user
    await update.message.reply_document(
        document=open(report_file, 'rb'),
        filename=os.path.basename(report_file),
        caption=f"Report generated successfully and sent to the {department}."
    )

    # Clean up local files
    os.remove(context.user_data['photo_path'])
    os.remove(report_file)
    context.user_data.clear()

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels and ends the conversation."""
    await update.message.reply_text(
        "Operation cancelled.", reply_markup=ReplyKeyboardRemove()
    )
    context.user_data.clear()
    return ConversationHandler.END

def main() -> None:
    """Run the bot."""
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
    entry_points=[CommandHandler("start", start)],
    states={
        PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
        USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_username)],
        TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_title)],
        MEDIA: [MessageHandler(filters.PHOTO | filters.VIDEO, get_media)],
        LOCATION: [MessageHandler(filters.LOCATION, get_location)],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
)

    application.add_handler(conv_handler)
    print("Bot is running... Press Ctrl-C to stop.")
    application.run_polling()

if __name__ == "__main__":
    main()