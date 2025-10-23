import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
import logging
from urllib.parse import urlparse
import requests
import io
import re
import time
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging to write to the script's directory
logging.basicConfig(
    level=logging.INFO,
    filename=os.path.join(os.path.dirname(__file__), 'bot.log'),
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Load bot token from environment variable (supports .env via python-dotenv)
# Prefer BOT_TOKEN, fall back to TELEGRAM_BOT_TOKEN for older setups
BOT_TOKEN = os.getenv('BOT_TOKEN') or os.getenv('TELEGRAM_BOT_TOKEN')
if not BOT_TOKEN:
    msg = (
        "BOT_TOKEN environment variable not set.\n"
        "Set the BOT_TOKEN environment variable or create a .env file with: BOT_TOKEN=your_bot_token_here\n"
        "PowerShell (session): $env:BOT_TOKEN = 'your_bot_token_here' ; python -u \"c:\\Users\\KANU\\Desktop\\Kanu\\DU Course\\bot.py\"\n"
        "Persistent (all sessions): setx BOT_TOKEN \"your_bot_token_here\"  # restart shell after setx"
    )
    logging.error(msg)
    raise ValueError(msg)
bot = telebot.TeleBot(BOT_TOKEN)

# Data structure with Google Drive URLs (replace YOUR_FILE_ID_x with actual IDs)
DATA = {
    'math': {
        'name': 'Mathematics',
        'courses': {
            'math101': {
                'name': 'Calculus I',
                'chapters': {
                    'ch1': {
                        'name': 'Limits and Continuity',
                        'materials': [
                            {'type': 'text', 'content': 'Introduction to Limits'},
                            {'type': 'file', 'url': 'https://docs.google.com/presentation/d/1-baRPvbLuOLKPiqOfHr1A5tCCvL5FWBU/edit?usp=drive_link&ouid=114631759128278174135&rtpof=true&sd=true', 'text': 'Chapter 1 Notes (PPTX)'},
                            {'type': 'link', 'url': 'https://example.com/math_ch1_lecture', 'text': 'Lecture Video'}
                        ]
                    },
                    'ch2': {
                        'name': 'Derivatives',
                        'materials': [
                            {'type': 'text', 'content': 'Derivative Rules'},
                            {'type': 'file', 'url': 'https://docs.google.com/presentation/d/1-baRPvbLuOLKPiqOfHr1A5tCCvL5FWBU/edit?usp=drive_link&ouid=114631759128278174135&rtpof=true&sd=true', 'text': 'Chapter 2 Slides (PDF)'},
                            {'type': 'link', 'url': 'https://example.com/math_ch2_notes', 'text': 'Online Notes'}
                        ]
                    }
                }
            },
            'math102': {
                'name': 'Calculus II',
                'chapters': {
                    'ch1': {
                        'name': 'Integrals',
                        'materials': [
                            {'type': 'text', 'content': 'Introduction to Integrals'},
                            {'type': 'file', 'url': 'https://docs.google.com/presentation/d/1-baRPvbLuOLKPiqOfHr1A5tCCvL5FWBU/edit?usp=drive_link&ouid=114631759128278174135&rtpof=true&sd=true', 'text': 'Integral Notes (PDF)'},
                            {'type': 'link', 'url': 'https://example.com/math102_ch1_video', 'text': 'Video Tutorial'}
                        ]
                    }
                }
            }
        }
    },
    'cs': {
        'name': 'Computer Science',
        'courses': {
            'cs201': {
                'name': 'Data Structures',
                'chapters': {
                    'ch1': {
                        'name': 'Arrays',
                        'materials': [
                            {'type': 'text', 'content': 'Array Operations'},
                            {'type': 'file', 'url': 'https://docs.google.com/presentation/d/1-baRPvbLuOLKPiqOfHr1A5tCCvL5FWBU/edit?usp=drive_link&ouid=114631759128278174135&rtpof=true&sd=true', 'text': 'Array Slides (PDF)'},
                            {'type': 'link', 'url': 'https://example.com/cs_ch1_guide', 'text': 'Study Guide'}
                        ]
                    }
                }
            }
        }
    }
}

# Welcome message with description for first-time users
@bot.message_handler(commands=['start'])
def start_message(message):
    welcome_text = (
        "🎓 *Welcome to University Course Bot!* 🎓\n\n"
        "This bot provides easy access to course materials for your studies at DU.\n"
        "📚 *How to Use:*\n"
        "- Click 'Select Department' to browse available departments.\n"
        "- Choose a course and then a chapter to view materials.\n"
        "- Materials include text notes, Google Drive files, and external links.\n"
        "- Navigate using buttons: 'Back' to return to the previous menu, 'Home' to start over.\n"
        "- Click 'Help' for guidance at any time.\n\n"
        "🚀 Get started now and explore your course resources!"
    )
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("Select Department", callback_data='select_dept'))
    markup.add(InlineKeyboardButton("Help", callback_data='help'))
    try:
        bot.send_message(message.chat.id, welcome_text, parse_mode='Markdown', reply_markup=markup)
        logging.info(f"Sent welcome message to chat ID: {message.chat.id}")
    except Exception as e:
        logging.error(f"Error sending welcome message: {str(e)}")
        bot.send_message(message.chat.id, "Error initializing bot. Please try /start again.")

# Help callback
@bot.callback_query_handler(func=lambda call: call.data == 'help')
def help_callback(call):
    help_text = (
        "ℹ️ *Help Menu*\n\n"
        "Navigate the bot using buttons:\n"
        "- Click 'Select Department' to choose a department.\n"
        "- Select a course and chapter to view materials.\n"
        "- Use 'Back' to return to the previous menu.\n"
        "- Use 'Home' to return to the start.\n\n"
        "Commands:\n"
        "/start - Return to the main menu\n"
    )
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
    try:
        bot.edit_message_text(help_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
        bot.answer_callback_query(call.id)
        logging.info(f"Sent help menu to chat ID: {call.message.chat.id}")
    except Exception as e:
        logging.error(f"Error sending help menu: {str(e)}")
        bot.send_message(call.message.chat.id, "Error displaying help. Please try again.")

# Handle "Select Department" button
@bot.callback_query_handler(func=lambda call: call.data == 'select_dept')
def select_department(call):
    markup = InlineKeyboardMarkup(row_width=2)
    for dept_id, dept in DATA.items():
        markup.add(InlineKeyboardButton(dept['name'], callback_data=f'dept_{dept_id}'))
    markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
    try:
        bot.edit_message_text("Choose a department:", call.message.chat.id, call.message.message_id, reply_markup=markup)
        bot.answer_callback_query(call.id)
        logging.info(f"Displayed departments for chat ID: {call.message.chat.id}")
    except Exception as e:
        logging.error(f"Error displaying departments: {str(e)}")
        bot.send_message(call.message.chat.id, "Error loading departments. Please try again.")

# Back to start (home)
@bot.callback_query_handler(func=lambda call: call.data == 'back_to_start')
def back_to_start(call):
    start_message(call.message)
    bot.answer_callback_query(call.id)

# Handle department, course, chapter callbacks
@bot.callback_query_handler(func=lambda call: call.data.startswith(('dept_', 'course_', 'chapter_', 'allchap_')))
def callback_query(call):
    data = call.data
    chat_id = call.message.chat.id
    message_id = call.message.message_id

    try:
        if data.startswith('dept_'):
            dept_id = data.split('_')[1]
            if dept_id not in DATA:
                raise ValueError(f"Invalid department ID: {dept_id}")
            markup = InlineKeyboardMarkup(row_width=2)
            for course_id, course in DATA[dept_id]['courses'].items():
                markup.add(InlineKeyboardButton(course['name'], callback_data=f'course_{dept_id}_{course_id}'))
            markup.add(InlineKeyboardButton("Back", callback_data='select_dept'))
            markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
            bot.edit_message_text(
                f"Department: {DATA[dept_id]['name']}\nChoose a course:",
                chat_id, message_id, reply_markup=markup
            )
            logging.info(f"Displayed courses for department {dept_id} to chat ID: {chat_id}")

        elif data.startswith('course_'):
            _, dept_id, course_id = data.split('_')
            if dept_id not in DATA or course_id not in DATA[dept_id]['courses']:
                raise ValueError(f"Invalid course ID: {course_id} in department {dept_id}")
            markup = InlineKeyboardMarkup(row_width=2)
            markup.add(InlineKeyboardButton("All Chapters", callback_data=f'allchap_{dept_id}_{course_id}'))
            for chapter_id, chapter in DATA[dept_id]['courses'][course_id]['chapters'].items():
                markup.add(InlineKeyboardButton(chapter['name'], callback_data=f'chapter_{dept_id}_{course_id}_{chapter_id}'))
            markup.add(InlineKeyboardButton("Back", callback_data=f'dept_{dept_id}'))
            markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
            bot.edit_message_text(
                f"Course: {DATA[dept_id]['courses'][course_id]['name']}\nSelect chapter or all:",
                chat_id, message_id, reply_markup=markup
            )
            logging.info(f"Displayed chapters for course {course_id} to chat ID: {chat_id}")

        elif data.startswith('chapter_'):
            _, dept_id, course_id, chapter_id = data.split('_')
            if (dept_id not in DATA or 
                course_id not in DATA[dept_id]['courses'] or 
                chapter_id not in DATA[dept_id]['courses'][course_id]['chapters']):
                raise ValueError(f"Invalid chapter ID: {chapter_id} in course {course_id}")
            chapter = DATA[dept_id]['courses'][course_id]['chapters'][chapter_id]
            bot.send_message(chat_id, f"Chapter: {chapter['name']}\n\nMaterials:", parse_mode='Markdown')
            
            # Send text materials
            text_materials = [m['content'] for m in chapter['materials'] if m['type'] == 'text']
            if text_materials:
                bot.send_message(chat_id, "\n".join(f"• {text}" for text in text_materials), parse_mode='Markdown')
            
            # Send URL-based materials: try to send 'file' types as actual documents
            url_materials = [m for m in chapter['materials'] if m['type'] in ('file', 'link')]
            if url_materials:
                # First send files as documents (download-and-send). Links will be shown as buttons.
                link_buttons = []
                for material in url_materials:
                    url = material.get('url')
                    parsed_url = urlparse(url)
                    if parsed_url.scheme not in ('http', 'https'):
                        bot.send_message(chat_id, f"• {material.get('text')}: Invalid URL")
                        logging.warning(f"Invalid URL: {url} in chapter {chapter_id}")
                        continue

                    if material.get('type') == 'file':
                        # Try to convert known Google Drive/Docs/Slides links to direct download/export URLs
                        drive_id_match = re.search(r'/d/([a-zA-Z0-9_-]+)', url)
                        download_url = None
                        filename = None
                        if 'docs.google.com/presentation' in url and drive_id_match:
                            file_id = drive_id_match.group(1)
                            # Export Google Slides as PPTX
                            download_url = f'https://docs.google.com/presentation/d/{file_id}/export/pptx'
                            filename = material.get('text') or f'{file_id}.pptx'
                        elif 'drive.google.com' in url and drive_id_match:
                            file_id = drive_id_match.group(1)
                            download_url = f'https://drive.google.com/uc?export=download&id={file_id}'
                            filename = material.get('text') or f'{file_id}'
                        else:
                            # Fallback: try the original URL
                            download_url = url
                            filename = material.get('text') or url.split('/')[-1][:64]

                        try:
                            resp = requests.get(download_url, timeout=15)
                            if resp.status_code == 200 and resp.content:
                                # Try to get filename from headers if available
                                cd = resp.headers.get('content-disposition')
                                if cd:
                                    m = re.search(r'filename\*=UTF-8''([^;\n]+)|filename="?([^";]+)"?', cd)
                                    if m:
                                        filename = (m.group(1) or m.group(2)).strip().strip('"')
                                # ensure filename has an extension if possible
                                if not re.search(r'\.[a-zA-Z0-9]{1,5}$', filename):
                                    # try to infer from response headers
                                    ctype = resp.headers.get('content-type', '')
                                    if 'presentation' in ctype or 'ppt' in ctype:
                                        filename = filename if filename.endswith('.pptx') else f'{filename}.pptx'
                                file_obj = io.BytesIO(resp.content)
                                file_obj.name = filename
                                bot.send_document(chat_id, file_obj, caption=material.get('text'))
                                logging.info(f"Sent document {filename} for chapter {chapter_id} to chat ID: {chat_id}")
                                continue
                            else:
                                logging.warning(f"Failed to download file from {download_url}; status {resp.status_code}")
                        except Exception as e:
                            logging.warning(f"Error downloading file {download_url}: {e}")

                        # If download failed, fall back to showing a URL button for this file
                        link_buttons.append(InlineKeyboardButton(f"{material.get('text')[:48]}", url=url))
                    else:
                        # regular link -> create a button
                        link_buttons.append(InlineKeyboardButton(f"{material.get('text')[:48]}", url=url))

                if link_buttons:
                    markup = InlineKeyboardMarkup(row_width=2)
                    markup.add(*link_buttons)
                    bot.send_message(chat_id, "Resources:", reply_markup=markup)
            
            # Navigation buttons
            markup = InlineKeyboardMarkup(row_width=2)
            markup.add(InlineKeyboardButton("Back", callback_data=f'course_{dept_id}_{course_id}'))
            markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
            bot.edit_message_text("Materials sent below.", chat_id, message_id, reply_markup=markup)
            logging.info(f"Sent materials for chapter {chapter_id} to chat ID: {chat_id}")

        elif data.startswith('allchap_'):
            _, dept_id, course_id = data.split('_')
            if dept_id not in DATA or course_id not in DATA[dept_id]['courses']:
                raise ValueError(f"Invalid course ID: {course_id} in department {dept_id}")
            bot.send_message(chat_id, f"All Materials: {DATA[dept_id]['courses'][course_id]['name']}", parse_mode='Markdown')
            for chapter_id, chapter in DATA[dept_id]['courses'][course_id]['chapters'].items():
                bot.send_message(chat_id, f"Chapter: {chapter['name']}", parse_mode='Markdown')
                
                # Send text materials
                text_materials = [m['content'] for m in chapter['materials'] if m['type'] == 'text']
                if text_materials:
                    bot.send_message(chat_id, "\n".join(f"  • {text}" for text in text_materials), parse_mode='Markdown')
                
                # Send URL-based materials (files and links) in requested button style
                url_materials = [m for m in chapter['materials'] if m['type'] in ('file', 'link')]
                if url_materials:
                    link_buttons = []
                    for material in url_materials:
                        url = material.get('url')
                        parsed_url = urlparse(url)
                        if parsed_url.scheme not in ('http', 'https'):
                            bot.send_message(chat_id, f"  • {material.get('text')}: Invalid URL")
                            logging.warning(f"Invalid URL: {url} in chapter {chapter_id}")
                            continue

                        if material.get('type') == 'file':
                            # Handle file similar to single-chapter flow
                            drive_id_match = re.search(r'/d/([a-zA-Z0-9_-]+)', url)
                            download_url = None
                            filename = None
                            if 'docs.google.com/presentation' in url and drive_id_match:
                                file_id = drive_id_match.group(1)
                                download_url = f'https://docs.google.com/presentation/d/{file_id}/export/pptx'
                                filename = material.get('text') or f'{file_id}.pptx'
                            elif 'drive.google.com' in url and drive_id_match:
                                file_id = drive_id_match.group(1)
                                download_url = f'https://drive.google.com/uc?export=download&id={file_id}'
                                filename = material.get('text') or f'{file_id}'
                            else:
                                download_url = url
                                filename = material.get('text') or url.split('/')[-1][:64]

                            try:
                                resp = requests.get(download_url, timeout=15)
                                if resp.status_code == 200 and resp.content:
                                    cd = resp.headers.get('content-disposition')
                                    if cd:
                                        m = re.search(r'filename\*=UTF-8''([^;\n]+)|filename="?([^";]+)"?', cd)
                                        if m:
                                            filename = (m.group(1) or m.group(2)).strip().strip('"')
                                    if not re.search(r'\.[a-zA-Z0-9]{1,5}$', filename):
                                        ctype = resp.headers.get('content-type', '')
                                        if 'presentation' in ctype or 'ppt' in ctype:
                                            filename = filename if filename.endswith('.pptx') else f'{filename}.pptx'
                                    file_obj = io.BytesIO(resp.content)
                                    file_obj.name = filename
                                    bot.send_document(chat_id, file_obj, caption=material.get('text'))
                                    logging.info(f"Sent document {filename} for chapter {chapter_id} to chat ID: {chat_id}")
                                    continue
                            except Exception as e:
                                logging.warning(f"Error downloading file {download_url}: {e}")

                            # fallback to link button
                            link_buttons.append(InlineKeyboardButton(f"{material.get('text')[:48]}", url=url))
                        else:
                            link_buttons.append(InlineKeyboardButton(f"{material.get('text')[:48]}", url=url))

                    if link_buttons:
                        markup = InlineKeyboardMarkup(row_width=2)
                        markup.add(*link_buttons)
                        bot.send_message(chat_id, "  Resources:", reply_markup=markup)
            
            # Navigation buttons
            markup = InlineKeyboardMarkup(row_width=2)
            markup.add(InlineKeyboardButton("Back", callback_data=f'course_{dept_id}_{course_id}'))
            markup.add(InlineKeyboardButton("Home", callback_data='back_to_start'))
            bot.edit_message_text("All materials sent below.", chat_id, message_id, reply_markup=markup)
            logging.info(f"Sent all materials for course {course_id} to chat ID: {chat_id}")

        bot.answer_callback_query(call.id)

    except Exception as e:
        logging.error(f"Callback error: {str(e)}")
        bot.send_message(chat_id, "An error occurred. Please try again or use /start.")
        bot.answer_callback_query(call.id)

# Run the bot
if __name__ == '__main__':
    logging.info("Bot is starting...")
    while True:
        try:
            # Ensure no webhook is set (prevents 409 Conflict when webhook was configured)
            try:
                bot.remove_webhook()
                logging.info("Removed existing webhook (if any)")
            except Exception:
                # non-fatal; continue to polling
                logging.info("No webhook to remove or remove_webhook failed")

            # Use skip_pending to avoid processing old updates that other instance may have handled
            bot.infinity_polling(timeout=10, long_polling_timeout=5, skip_pending=True)
        except Exception as e:
            logging.error(f"Polling error: {e}")
            time.sleep(5)  # Retry after 5 seconds

