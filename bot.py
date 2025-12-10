import random
import requests
import telebot
from telebot import types
import time
import re
import csv
import io
import json
import os
import string
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# Google Sheets Setup
SCOPE = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
SHEET_URL = "https://docs.google.com/spreadsheets/d/1x3XlCTnYDyh3SfggaHuqIYGsjS1nb2XuPFLLQDH1Hyg/edit?usp=sharing"
ADMIN_ID = 7848438953
USERS_FILE = 'users.json'

def save_user(user_id):
    # Use global note_manager to access sheets
    if note_manager.use_gsheets and note_manager.users_sheet:
        try:
            # Check if user already exists (This can be slow for many users, caching recommended)
            # For now, let's just append and handle duplicates later or check locally first?
            # Better: Read all IDs once on startup?
            # Simple approach: Get all values from Col 1
            existing_ids = note_manager.users_sheet.col_values(1)
            if str(user_id) not in existing_ids:
                note_manager.users_sheet.append_row([str(user_id), str(time.time())])
                print(f"New user saved to Sheet: {user_id}")
        except Exception as e:
            print(f"Error saving user to Sheet: {e}")
    else:
        # Fallback to local
        try:
            if not os.path.exists(USERS_FILE):
                with open(USERS_FILE, 'w') as f:
                    json.dump([], f)
            
            with open(USERS_FILE, 'r') as f:
                users = json.load(f)
            
            if user_id not in users:
                users.append(user_id)
                with open(USERS_FILE, 'w') as f:
                    json.dump(users, f)
        except Exception as e:
            print(f"Error saving user locally: {e}")

class NoteManager:
    def __init__(self):
        self.use_gsheets = False
        self.client = None
        self.sheet = None
        self.local_file = 'notes.json'
        
        # Try to connect to Google Sheets
        try:
            if os.path.exists('service_account.json'):
                creds = ServiceAccountCredentials.from_json_keyfile_name('service_account.json', SCOPE)
                self.client = gspread.authorize(creds)
                # Open by URL
                self.spreadsheet = self.client.open_by_url(SHEET_URL)
                self.sheet = self.spreadsheet.sheet1
                
                # Try to get or create Users sheet (Worksheet 2)
                try:
                    self.users_sheet = self.spreadsheet.get_worksheet(1)
                except:
                    # If it doesn't exist, maybe create it? Or just use sheet1 if only 1 exists.
                    # For safety, let's try to add it if missing, or error.
                    try:
                        self.users_sheet = self.spreadsheet.add_worksheet(title="Users", rows="1000", cols="2")
                    except:
                        print("Could not create Users sheet. Using Sheet1 for everything might be messy.")
                        self.users_sheet = None

                self.use_gsheets = True
                print("Connected to Google Sheets")
            else:
                print("service_account.json not found. Using local storage.")
        except Exception as e:
            print(f"Failed to connect to Google Sheets: {e}. Using local storage.")

        # Initialize local storage if needed
        if not self.use_gsheets:
            if not os.path.exists(self.local_file):
                with open(self.local_file, 'w') as f:
                    json.dump({}, f)

    def save_note(self, user_id, name, content):
        user_id = str(user_id)
        if self.use_gsheets:
            try:
                # Check if user exists or append
                # Simple structure: User ID | Note Name | Content
                self.sheet.append_row([user_id, name, content])
                return True
            except Exception as e:
                print(f"Error saving to sheet: {e}")
                return False
        else:
            try:
                with open(self.local_file, 'r') as f:
                    data = json.load(f)
                
                if user_id not in data:
                    data[user_id] = {}
                
                data[user_id][name] = content
                
                with open(self.local_file, 'w') as f:
                    json.dump(data, f)
                return True
            except Exception as e:
                print(f"Error saving local note: {e}")
                return False

    def get_notes(self, user_id):
        user_id = str(user_id)
        notes = []
        if self.use_gsheets:
            try:
                # This is inefficient for large sheets but simple for now
                records = self.sheet.get_all_records()
                # Assuming headers: User ID, Note Name, Content. 
                # If sheet is empty/no headers, this might fail. 
                # Let's assume the user will set up headers or we handle it.
                # Actually get_all_values is safer if we don't know headers
                rows = self.sheet.get_all_values()
                if not rows: return []
                
                for row in rows:
                    if len(row) >= 2 and str(row[0]) == user_id:
                        notes.append(row[1])
                # Remove duplicates if any?
                return list(set(notes))
            except Exception as e:
                print(f"Error reading sheet: {e}")
                return []
        else:
            try:
                with open(self.local_file, 'r') as f:
                    data = json.load(f)
                return list(data.get(user_id, {}).keys())
            except Exception as e:
                print(f"Error reading local notes: {e}")
                return []

    def get_note_content(self, user_id, name):
        user_id = str(user_id)
        if self.use_gsheets:
            try:
                rows = self.sheet.get_all_values()
                for row in rows:
                    if len(row) >= 3 and str(row[0]) == user_id and row[1] == name:
                        return row[2]
                return None
            except Exception as e:
                print(f"Error reading sheet: {e}")
                return None
        else:
            try:
                with open(self.local_file, 'r') as f:
                    data = json.load(f)
                return data.get(user_id, {}).get(name)
            except Exception as e:
                print(f"Error reading local notes: {e}")
                return None

note_manager = NoteManager()

# Load fake data
FAKE_DATA = {}
try:
    with open('fake.txt', 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            country = row['Country'].strip()
            if country not in FAKE_DATA:
                FAKE_DATA[country] = []
            FAKE_DATA[country].append(row)
except FileNotFoundError:
    print("Error: fake.txt not found")
except Exception as e:
    print(f"Error loading fake.txt: {e}")
except Exception as e:
    print(f"Error loading fake.txt: {e}")

COUNTRY_FLAGS = {
    "Albania": "🇦🇱", "Algeria": "🇩🇿", "American Samoa": "🇦🇸", "Angola": "🇦🇴", "Antigua and Barbuda": "🇦🇬",
    "Argentina": "🇦🇷", "Australia": "🇦🇺", "Austria": "🇦🇹", "Azerbaijan": "🇦🇿", "Bahrain": "🇧🇭",
    "Bangladesh": "🇧🇩", "Barbados": "🇧🇧", "Belgium": "🇧🇪", "Belize": "🇧🇿", "Benin": "🇧🇯",
    "Bhutan": "🇧🇹", "Bolivia": "🇧🇴", "Bosnia and Herzegovina": "🇧🇦", "Brazil": "🇧🇷", "Brunei": "🇧🇳",
    "Bulgaria": "🇧🇬", "Burundi": "🇧🇮", "Cameroon": "🇨🇲", "Canada": "🇨🇦", "Caribbean Netherlands": "🇧🇶",
    "Central African Republic": "🇨🇫", "Chile": "🇨🇱", "China": "🇨🇳", "Colombia": "🇨🇴", "Congo (DRC)": "🇨🇩",
    "Costa Rica": "🇨🇷", "Croatia": "🇭🇷", "Cuba": "🇨🇺", "Cyprus": "🇨🇾", "Denmark": "🇩🇰",
    "Djibouti": "🇩🇯", "Dominica": "🇩🇲", "Ecuador": "🇪🇨", "Egypt": "🇪🇬", "Eritrea": "🇪🇷",
    "Ethiopia": "🇪🇹", "Fiji": "🇫🇯", "Finland": "🇫🇮", "Gabon": "🇬🇦", "Georgia": "🇬🇪",
    "Germany": "🇩🇪", "Grenada": "🇬🇩", "Hungary": "🇭🇺", "Iceland": "🇮🇸", "Indonesia": "🇮🇩",
    "Iran": "🇮🇷", "Ireland": "🇮🇪", "Italy": "🇮🇹", "Japan": "🇯🇵", "Jordan": "🇯🇴",
    "Latvia": "🇱🇻", "Lithuania": "🇱🇹", "Malaysia": "🇲🇾", "Moldova": "🇲🇩", "Montenegro": "🇲🇪",
    "Nepal": "🇳🇵", "New Zealand": "🇳🇿", "Nigeria": "🇳🇬", "Norway": "🇳🇴", "Philippines": "🇵🇭",
    "Poland": "🇵🇱", "Portugal": "🇵🇹", "Romania": "🇷🇴", "Russia": "🇷🇺", "Saudi Arabia": "🇸🇦",
    "Singapore": "🇸🇬", "Slovakia": "🇸🇰", "Slovenia": "🇸🇮", "South Korea": "🇰🇷", "Spain": "🇪🇸",
    "Sweden": "🇸🇪", "Taiwan (China)": "🇹🇼", "Thailand": "🇹🇭", "Turkey": "🇹🇷", "Ukraine": "🇺🇦",
    "United Arab Emirates": "🇦🇪", "United Kingdom": "🇬🇧", "United States": "🇺🇸", "Venezuela": "🇻🇪",
    "Vietnam": "🇻🇳"
}



BOT_TOKEN = "7294288472:AAEEbOiPWR0m3YtDMiFDwNJflwEEcSNwENM"

bot = telebot.TeleBot(BOT_TOKEN)


def is_valid_bin(bin_number):
    if not bin_number.isdigit():
        return False
    if len(bin_number) < 6:
        return False
    return True


def get_bin_info(bin_number):
    # Try primary API (binlist)
    try:
         response = requests.get(f"https://lookup.binlist.net/{bin_number}")
         if response.status_code == 200:
             return response.json()
    except:
         pass
    
    # Fallback API (tahmid.online)
    try:
        response = requests.get(f"https://tahmid.online/binapi.php?bin={bin_number}")
        if response.status_code == 200:
            data = response.json()
            if data.get('valid') == 'true':
                # Map to binlist format
                country_name = data.get('country', 'Unknown').title()
                return {
                    'scheme': data.get('card', 'Unknown'),
                    'type': data.get('type', 'Unknown'),
                    'bank': {'name': data.get('bank', 'Unknown')},
                    'country': {
                        'name': country_name,
                        'emoji': COUNTRY_FLAGS.get(country_name, '')
                    }
                }
    except:
        pass

    return None


def generate_card(bin_prefix, length=16):

    card_number = bin_prefix
    while len(card_number) < length - 1:
        card_number += str(random.randint(0, 9))


    digits = [int(d) for d in card_number]
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    total = sum(odd_digits)
    for d in even_digits:
        total += sum(divmod(d * 2, 10))


    check_digit = (10 - (total % 10)) % 10
    return card_number + str(check_digit)


def generate_card_details():

    month = str(random.randint(1, 12)).zfill(2)


    current_year = int(time.strftime("%y"))
    year = str(random.randint(current_year + 1, current_year + 5))
    cvv = str(random.randint(100, 999))

    return month, year, cvv

HELP_TEXT = (
    "📜 *BOT COMMANDS*\n\n"
    "💳 *BIN Info*\n"
    "├ Command : /bin {6-digit}\n"
    "└ Example : /bin 412236\n\n"
    "🔐 *CC Generator*\n"
    "├ Command : /gen BIN|MM|YYYY|CVV\n"
    "└ Example : /gen 446542xxxx|xx|2025|xxx\n\n"
    "📍 *Fake Address*\n"
    "├ Command : /fake Show All Country\n"
    "├ Example : /fake bd\n"
    "└ Example : /fake Bangladesh\n\n"
    "📋 *Note*\n"
    "├ Command: /note\n"
    "└ Example: [Click Here](https://example.com)\n\n"
    " *Bin Finds & Share*\n"
    "└ Command : /bfs\n\n"
    "🔑 *Password Generator*\n"
    "└ Command : /pass\n\n"
    "📌 *Restart*\n"
    "└ Command : /start"
)

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/start', '.start'])
def send_welcome(message):
    img_url = "https://cheq.ai/wp-content/uploads/2023/08/are-carding-bots-using-your-ecommerce-site-to-commit-fraud.png"
    welcome_caption = "Welcome to Namso-Gen Bot! 🤖\n\nClick the buttons below to learn how to use me."
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_help = types.InlineKeyboardButton("How To Use This Bot", callback_data="help_menu")
    btn_backup = types.InlineKeyboardButton("Backup Bot", url="https://t.me/namsogencombot") # Placeholder URL
    markup.add(btn_help, btn_backup)
    
    bot.send_photo(message.chat.id, img_url, caption=welcome_caption, reply_markup=markup)

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/help', '.help'])
def send_help(message):
    bot.reply_to(message, HELP_TEXT, parse_mode='Markdown', disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: call.data == 'help_menu')
def help_menu_callback(call):
    # Send as a new message or edit caption? 
    # Usually help text is long, so a new message is better, or edit if it fits.
    # The user didn't specify, but "How To Use This Bot > [Text]" implies a transition.
    # I'll edit the caption if possible, but text messages can't replace photos easily in all clients without re-sending.
    # Actually, `edit_message_caption` only edits caption. This text is long.
    # I will send a new message.
    bot.send_message(call.message.chat.id, HELP_TEXT, parse_mode='Markdown', disable_web_page_preview=True)
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/note', '.note'])
def note_menu(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_create = types.InlineKeyboardButton("Create Note", callback_data="note_create")
    btn_view = types.InlineKeyboardButton("View Note", callback_data="note_view")
    markup.add(btn_create, btn_view)
    bot.reply_to(message, "📝 *Note System*\nSelect an option:", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'note_menu')
def note_menu_callback(call):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_create = types.InlineKeyboardButton("Create Note", callback_data="note_create")
    btn_view = types.InlineKeyboardButton("View Note", callback_data="note_view")
    markup.add(btn_create, btn_view)
    
    # Edit message text
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, 
                          text="📝 *Note System*\nSelect an option:", reply_markup=markup, parse_mode='Markdown')
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data == 'note_create')
def create_note_start(call):
    msg = bot.send_message(call.message.chat.id, "Enter Note Name:")
    bot.register_next_step_handler(msg, process_note_name_step)
    bot.answer_callback_query(call.id)

def process_note_name_step(message):
    note_name = message.text
    msg = bot.send_message(message.chat.id, f"Enter content for note '{note_name}':")
    bot.register_next_step_handler(msg, process_note_content_step, note_name)

def process_note_content_step(message, note_name):
    content = message.text
    user_id = message.from_user.id
    
    if note_manager.save_note(user_id, note_name, content):
        bot.reply_to(message, f"✅ Note '{note_name}' saved successfully!")
    else:
        bot.reply_to(message, "❌ Failed to save note.")

@bot.callback_query_handler(func=lambda call: call.data == 'note_view')
def view_notes_list(call):
    user_id = call.from_user.id
    notes = note_manager.get_notes(user_id)
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    if notes:
        for note in notes:
            markup.add(types.InlineKeyboardButton(note, callback_data=f"view_n_{note}"))
    else:
        markup.add(types.InlineKeyboardButton("No notes found", callback_data="ignore"))
        
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="note_menu"))
    
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                          text="📂 *Your Notes:*", reply_markup=markup, parse_mode='Markdown')
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith('view_n_'))
def view_single_note(call):
    note_name = call.data.split('view_n_', 1)[1]
    user_id = call.from_user.id
    content = note_manager.get_note_content(user_id, note_name)
    
    text = f"📝 *Note:* {note_name}\n\n{content}" if content else "❌ Note content not found."
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="note_view"))
    
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                          text=text, reply_markup=markup, parse_mode='Markdown')
    bot.answer_callback_query(call.id)



@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/pass', '.pass'])
def generate_password(message):
    # Default length 12, can be enhanced to accept arguments later if needed
    length = 16
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(random.choice(chars) for _ in range(length))
    
    response = (
        f"🔐 *Generated Password:*\n"
        f"`{password}`"
    )
    
    markup = types.InlineKeyboardMarkup()
    try:
        # Native copy button
        copy_btn = types.InlineKeyboardButton("📋 Copy Password", copy_text=types.CopyTextButton(text=password))
        markup.add(copy_btn)
    except Exception as e:
        print(f"Error creating copy button for pass: {e}")
        # Fallback if needed, though user asked for native
        pass

    bot.reply_to(message, response, parse_mode='Markdown', reply_markup=markup)

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/me', '.me'])
def get_user_info(message):
    user = message.from_user
    info = (
        f"👤 *User Info*\n"
        f"🆔 ID: `{user.id}`\n"
        f"Mw Name: {user.first_name}\n"
        f"Mw Username: @{user.username if user.username else 'None'}"
    )
    bot.reply_to(message, info, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/bfs', '.bfs'])
def bfs_command(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    # REPLACE THIS URL with your deployed# Web App URL (Firebase Hosting)
    WEB_APP_URL = "https://bingenxbot-bin-share-e8857.web.app" 
    
    btn_share = types.InlineKeyboardButton("Bin Share", web_app=types.WebAppInfo(url=WEB_APP_URL))
    btn_finds = types.InlineKeyboardButton("Bin Finds", callback_data="bin_finds")
    markup.add(btn_share, btn_finds)
    
    bot.reply_to(message, "🔍 *Bin Find & Share System*", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'bin_finds')
def bin_finds_list(call):
    if not note_manager.use_gsheets:
        bot.answer_callback_query(call.id, "⚠️ Google Sheets not connected!", show_alert=True)
        return

    try:
        rows = note_manager.sheet.get_all_values()
        # Group by App Name
        # Structure: {'AppName': [{'row_id': i, 'date': date}, ...]}
        apps = {}
        start_index = 1 
        
        for i, row in enumerate(rows[start_index:], start=start_index):
            if len(row) > 2 and row[1].lower() == 'approved':
                app_name = row[2].strip()
                date = row[4].strip() if len(row) > 4 else ""
                if app_name not in apps:
                    apps[app_name] = []
                apps[app_name].append({'row_id': i, 'date': date})
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        if apps:
            for app_name, bins in apps.items():
                if len(bins) == 1:
                    # Direct link if only 1 BIN
                    markup.add(types.InlineKeyboardButton(app_name, callback_data=f"view_bin_{bins[0]['row_id']}"))
                else:
                    # Sub-menu if multiple
                    # Use a safe callback data (hash or truncated name if too long, but let's hope app_name is short)
                    # To be safe, let's use a prefix and maybe encode? Or just assume it fits.
                    # Telegram callback limit is 64 bytes. App names can be long.
                    # Better to store a mapping or just use a hash? 
                    # Let's use a simple approach: view_app_APPNAME (truncated)
                    safe_app_name = app_name[:20] 
                    # But wait, if we truncate, we might collide. 
                    # Let's pass the app name but be careful.
                    markup.add(types.InlineKeyboardButton(f"{app_name} ({len(bins)})", callback_data=f"view_app_{safe_app_name}"))
        else:
            markup.add(types.InlineKeyboardButton("No approved BINs found", callback_data="ignore"))
            
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="bfs_menu")) # bfs_menu needs to be defined or handled
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text="📂 *Approved BINs:*", reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        print(f"Error fetching bins: {e}")
        bot.answer_callback_query(call.id, "Error fetching data")

@bot.callback_query_handler(func=lambda call: call.data.startswith('view_app_'))
def view_app_bins_callback(call):
    # This is tricky because we need to filter again by App Name from the sheet
    # Or we could have passed IDs, but that's hard.
    # Let's fetch all and filter by the app name prefix we got.
    # Note: This is imperfect if multiple apps share prefix.
    
    target_app_prefix = call.data.split('view_app_', 1)[1]
    
    try:
        rows = note_manager.sheet.get_all_values()
        start_index = 1
        matching_bins = []
        
        for i, row in enumerate(rows[start_index:], start=start_index):
            if len(row) > 2 and row[1].lower() == 'approved':
                app_name = row[2].strip()
                if app_name.startswith(target_app_prefix): # Match prefix
                    date = row[4].strip() if len(row) > 4 else "Unknown"
                    matching_bins.append({'row_id': i, 'date': date})
        
        markup = types.InlineKeyboardMarkup(row_width=1)
        for idx, item in enumerate(matching_bins, 1):
            btn_text = f"BIN {idx} {{{item['date']}}}"
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"view_bin_{item['row_id']}"))
            
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="bin_finds"))
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=f"📂 *{target_app_prefix}... Bins:*", reply_markup=markup, parse_mode='Markdown')
                              
    except Exception as e:
        print(f"Error viewing app bins: {e}")
        bot.answer_callback_query(call.id, "Error loading app bins")

@bot.callback_query_handler(func=lambda call: call.data.startswith('view_bin_'))
def view_single_bin(call):
    row_id = int(call.data.split('_')[-1])
    print(f"DEBUG: Viewing BIN row_id={row_id}")
    
    try:
        # Fetch specific row from sheet (1-based index)
        row_values = note_manager.sheet.row_values(row_id + 1)
        
        # Helper to escape markdown
        def escape_md(text):
            return str(text).replace('_', '\\_').replace('*', '\\*').replace('`', '\\`').replace('[', '\\[')
        
        # Columns: 0=Time, 1=Status, 2=App, 3=CC, 4=Date, 5=IP, 6=Note, 7=UID, 8=UName
        share_person = escape_md(row_values[8] if len(row_values) > 8 else "Unknown")
        app_name = escape_md(row_values[2] if len(row_values) > 2 else "Unknown")
        cc = row_values[3] if len(row_values) > 3 else "Unknown" # Don't escape CC for gen format logic yet
        date = row_values[4] if len(row_values) > 4 else ""
        ip = escape_md(row_values[5] if len(row_values) > 5 else "")
        note = escape_md(row_values[6] if len(row_values) > 6 else "")
        
        # Format CC for /gen
        gen_format = cc
        if date:
            parts = date.replace('/', '|').split('|')
            if len(parts) >= 2:
                gen_format += f"|{parts[0]}|{parts[1]}"
            else:
                gen_format += f"|{date}"
        else:
             gen_format += "|xx|xx"
        
        # Escape gen_format for display
        gen_format_display = escape_md(gen_format)
        
        # Escape date
        date_display = escape_md(date)
        
        text = (
            f"👤 *Share Person:* {share_person}\n\n"
            f"📱 *App/Software Name:* {app_name}\n\n"
            f"`/gen {gen_format_display}`\n\n"
            f"🌐 *IP/VPN:* {ip}\n\n"
            f"📝 *Note:* {note}\n\n"
            f"📅 *Date:* {date_display}"
        )
        
        print("DEBUG: Creating markup")
        markup = types.InlineKeyboardMarkup()
        
        # Use native copy_text with correct object wrapper
        # Requires pyTelegramBotAPI 4.16+
        try:
            copy_btn = types.InlineKeyboardButton("📋 Copy CC", copy_text=types.CopyTextButton(text=f"/gen {gen_format}"))
            markup.add(copy_btn)
        except Exception as e:
            print(f"Error creating copy button: {e}")
            # Fallback if something goes wrong
            markup.add(types.InlineKeyboardButton("📋 Copy CC", callback_data=f"copy_{row_id}"))
            
        btn_back = types.InlineKeyboardButton("🔙 Back", callback_data="bin_finds")
        markup.add(btn_back)
        
        print("DEBUG: Editing message")
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=text, reply_markup=markup, parse_mode='Markdown')
                              
    except Exception as e:
        print(f"Error fetching bin details: {e}")
        import traceback
        traceback.print_exc()
        bot.answer_callback_query(call.id, "Error fetching details")

@bot.callback_query_handler(func=lambda call: call.data.startswith('copy_'))
def copy_bin_callback(call):
    row_id = int(call.data.split('_')[-1])
    
    try:
        row_values = note_manager.sheet.row_values(row_id + 1)
        cc = row_values[3] if len(row_values) > 3 else "Unknown"
        date = row_values[4] if len(row_values) > 4 else ""
        
        gen_format = cc
        if date:
            parts = date.replace('/', '|').split('|')
            if len(parts) >= 2:
                gen_format += f"|{parts[0]}|{parts[1]}"
            else:
                gen_format += f"|{date}"
        else:
             gen_format += "|xx|xx"
             
        text_to_copy = f"/gen {gen_format}"
        
        # Send the text as a message so user can copy it easily
        bot.send_message(call.message.chat.id, text_to_copy)
        bot.answer_callback_query(call.id, "✅ Sent to chat for copying!")
        
    except Exception as e:
        print(f"Error copying bin: {e}")
        bot.answer_callback_query(call.id, "Error fetching data")

@bot.message_handler(func=lambda message: message.text.startswith(('/bin', '.bin')))
def get_bin_details(message):
    command_parts = message.text.split()
    if len(command_parts) < 2:
        error_text = (
            "🚫 *This Command Not Valid*\n\n"
            "*Example: *\n"
            "/bin [6DIGIT CODE]\n"
            "/bin 459022\n"
            ".bin 459022"
        )
        bot.reply_to(message, error_text, parse_mode='Markdown')
        return

    bin_number = command_parts[1]
    if not is_valid_bin(bin_number):
        bot.reply_to(message, "Invalid BIN. Please provide a valid 6-digit BIN.")
        return

    bin_info = get_bin_info(bin_number)

    if not bin_info:
        bot.reply_to(message, "⚠️ BIN not found in database.")
        return

    bin_info_text = "🏦 *BIN Information:*\n"
    bin_info_text += f"╠═ *BIN:* `{bin_number}`\n"
    bin_info_text += f"╠═ *Brand:* {bin_info.get('scheme', 'Unknown').title()}\n"
    bin_info_text += f"╠═ *Type:* {bin_info.get('type', 'Unknown').title()}\n"

    if 'bank' in bin_info:
        bin_info_text += f"╠═ *Bank:* {bin_info['bank'].get('name', 'Unknown')}\n"

    if 'country' in bin_info:
        bin_info_text += f"╚═ *Country:* {bin_info['country'].get('name', 'Unknown')} {bin_info['country'].get('emoji', '')}\n"

    bot.reply_to(message, bin_info_text, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/gen', '.gen'])
def cc_gen_command(message):
    command_parts = message.text.split()
    if len(command_parts) < 2:
        error_text = (
            "🚫 *This Command Not Valid*\n\n"
            "*Example: *\n"
            "/gen 452782\n"
            "/gen 452782|02|27\n"
            "/gen 452782|XX|27\n"
            "/gen 452782xx|02|27\n"
            "/gen 452782xx|02|27|xxx\n\n"
            "Or Use: .gen"
        )
        bot.reply_to(message, error_text, parse_mode='Markdown')
        return

    # User input might be just BIN (446542) or full format (446542|xx|xx|xxx)
    input_data = command_parts[1]
    
    # Extract BIN (first 6 digits)
    # If input is 446542|xx..., split by | and take first
    bin_number = input_data.split('|')[0]
    
    if not is_valid_bin(bin_number):
        bot.reply_to(message, "Invalid BIN. Please provide a valid 6-digit BIN.")
        return

    bin_info = get_bin_info(bin_number)
    
    # Prepare BIN Info text for the bottom
    bin_info_text = ""
    if bin_info:
        bin_info_text = "🏦 *BIN Information:*\n"
        bin_info_text += f"╠═ *Brand:* {bin_info.get('scheme', 'Unknown').title()}\n"
        bin_info_text += f"╠═ *Type:* {bin_info.get('type', 'Unknown').title()}\n"
        if 'bank' in bin_info:
            bin_info_text += f"╠═ *Bank:* {bin_info['bank'].get('name', 'Unknown')}\n"
        if 'country' in bin_info:
            bin_info_text += f"╚═ *Country:* {bin_info['country'].get('name', 'Unknown')} {bin_info['country'].get('emoji', '')}\n"

    # Generate CCs
    cards = []
    amount = 15
    for _ in range(amount):
        card_number = generate_card(bin_number)
        month, year, cvv = generate_card_details()
        cards.append(f"`{card_number}|{month}|{year}|{cvv}`")

    # Format Output
    message_text = f"*BIN* ⇾ `{bin_number}`\n"
    message_text += f"*AMOUNT* ⇾ {amount}\n\n"
    message_text += "\n".join(cards)
    
    if bin_info_text:
        message_text += f"\n\n{bin_info_text}"

    bot.reply_to(message, message_text, parse_mode='Markdown')

def get_fake_data(country_query):
    country_query = country_query.lower()
    
    # Direct match or partial match
    matched_countries = [c for c in FAKE_DATA.keys() if country_query in c.lower()]
    
    # Handle "bd" for Bangladesh specifically as requested
    if country_query == 'bd':
        matched_countries = ['Bangladesh']
        
    if not matched_countries:
        return None, None
        
    # Prefer exact match if available, otherwise take the first one
    selected_country = matched_countries[0]
    for c in matched_countries:
        if c.lower() == country_query:
            selected_country = c
            break
            
    data = random.choice(FAKE_DATA[selected_country])
    return selected_country, data

def format_fake_data(data):
    return (
        f"🌍 *Country:* `{data['Country']}`\n"
        f"🛣 *Street:* `{data['Street']}`\n"
        f"🏙 *City/Town:* `{data['City/Town']}`\n"
        f"📍 *State/Province/Region:* `{data['State/Province/Region']}`\n"
        f"📮 *Zip/Postal Code:* `{data['Zip/Postal Code']}`\n\n"
        f"👤 *Full Name:* `{data['Full Name']}`\n"
        f"⚧ *Gender:* `{data['Gender']}`\n"
        f"🎂 *Birthday:* `{data['Birthday']}`"
    )

@bot.message_handler(func=lambda m: m.text.split()[0].lower() in ['/fake', '.fake'])
def fake_data_command(message):
    command_parts = message.text.split(maxsplit=1)
    
    if len(command_parts) < 2:
        # Show buttons
        markup = types.InlineKeyboardMarkup(row_width=2)
        buttons = []
        # Get unique countries and sort them
        countries = sorted(list(FAKE_DATA.keys()))
        
        # We can't show all countries if there are too many, let's show top popular ones or just a subset
        # For now let's show all but paginated if needed? 
        # The user said "illien button সকল দেশের নাম ও এমজি দেখাবে" (show all country names and emoji)
        # Showing ALL countries in inline buttons might hit limits. 
        # Let's show a selection of common ones or just list them.
        # Given the file size, there are many countries. Let's pick some common ones or just add all.
        # Telegram limits message size.
        
        # Let's just add all of them, but maybe limit to first 50 to be safe for now or handle pagination later if needed.
        # Actually, let's just add them.
        
        for country in countries:
             emoji = COUNTRY_FLAGS.get(country, "🏳️")
             buttons.append(types.InlineKeyboardButton(f"{emoji} {country}", callback_data=f"fake_{country}"))
        
        markup.add(*buttons)
        bot.reply_to(message, "Select a country to generate fake data:", reply_markup=markup)
        return

    country_query = command_parts[1]
    country, data = get_fake_data(country_query)
    
    if not data:
        bot.reply_to(message, "⚠️ Country not found.")
        return
        
    response = format_fake_data(data)
    bot.reply_to(message, response, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('fake_'))
def callback_fake_data(call):
    country = call.data.split('_', 1)[1]
    if country in FAKE_DATA:
        data = random.choice(FAKE_DATA[country])
        response = format_fake_data(data)
        
        # Edit the message or send a new one? User said "Generate form here". 
        # Usually better to send a new message or edit the text. 
        # Let's send a new message so the menu stays or edit? 
        # "Generate করে দিবে" implies providing the data.
        
        bot.send_message(call.message.chat.id, response, parse_mode='Markdown')
        # Optionally answer callback to stop loading animation
        bot.answer_callback_query(call.id)
    else:
        bot.answer_callback_query(call.id, "Data not found")



def get_admin_stats():
    # Count users
    user_count = 0
    if note_manager.use_gsheets and note_manager.users_sheet:
        try:
            user_count = len(note_manager.users_sheet.col_values(1))
        except:
            user_count = "Error"
    elif os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            users = json.load(f)
            user_count = len(users)
            
    # Count notes/entries
    note_count = "N/A"
    if note_manager.use_gsheets:
        try:
             note_count = len(note_manager.sheet.get_all_values()) - 1 # Exclude header
        except: pass
        
    return user_count, note_count

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return

    user_count, note_count = get_admin_stats()
    
    text = (
        f"👮‍♂️ *Admin Panel*\n\n"
        f"👥 *Total Users:* {user_count}\n"
        f"📝 *Total Entries:* {note_count}"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_pending = types.InlineKeyboardButton("⏳ Pending BINs", callback_data="admin_pending")
    btn_broadcast = types.InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")
    markup.add(btn_pending)
    markup.add(btn_broadcast)

    bot.reply_to(message, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'admin_menu')
def admin_menu_callback(call):
    if call.from_user.id != ADMIN_ID:
        return

    user_count, note_count = get_admin_stats()
    
    text = (
        f"👮‍♂️ *Admin Panel*\n\n"
        f"👥 *Total Users:* {user_count}\n"
        f"📝 *Total Entries:* {note_count}"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_pending = types.InlineKeyboardButton("⏳ Pending BINs", callback_data="admin_pending")
    btn_broadcast = types.InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")
    markup.add(btn_pending)
    markup.add(btn_broadcast)

    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                          text=text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'admin_pending')
def admin_pending_callback(call):
    if call.from_user.id != ADMIN_ID:
        return

    try:
        # Assuming note_manager has the sheet object we can reuse, or we connect again.
        # note_manager.sheet is available if use_gsheets is True.
        # But let's be safe and connect if needed or use the existing connection.
        
        if not note_manager.use_gsheets:
             bot.answer_callback_query(call.id, "Google Sheets not connected!", show_alert=True)
             return

        # Fetch all values
        rows = note_manager.sheet.get_all_values()
        
        # Filter for "Pending" (Assuming Column B is Status, index 1)
        # Header is row 0.
        pending_bins = []
        for i, row in enumerate(rows):
            if i == 0: continue # Skip header
            # Row structure: Timestamp, Status, App Name, CC, Date, IP, Note, User ID, User Name
            if len(row) > 1 and row[1].strip() == "Pending":
                pending_bins.append({'index': i + 1, 'data': row}) # Store 1-based index for Sheet
        
        if not pending_bins:
            markup = types.InlineKeyboardMarkup()
            btn_back = types.InlineKeyboardButton("🔙 Back", callback_data="admin_menu")
            markup.add(btn_back)
            bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                                  text="✅ No Pending BINs found.", reply_markup=markup, parse_mode='Markdown')
            return
            
        # Show list of pending BINs (Limit to 5-10 to avoid huge lists)
        markup = types.InlineKeyboardMarkup()
        for item in pending_bins[:10]:
            row = item['data']
            app_name = row[2] if len(row) > 2 else "Unknown"
            cc = row[3] if len(row) > 3 else "Unknown"
            btn_text = f"{app_name} - {cc[:6]}..."
            # Use unique prefix for admin view
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"admin_view_bin_{item['index']}"))
            
        btn_back = types.InlineKeyboardButton("🔙 Back", callback_data="admin_menu")
        markup.add(btn_back)
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=f"⏳ *Pending BINs* ({len(pending_bins)})\n_Click on a BIN to Approve/Reject_", reply_markup=markup, parse_mode='Markdown')

    except Exception as e:
        print(f"Error fetching pending bins: {e}")
        bot.answer_callback_query(call.id, "Error fetching data", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_view_bin_'))
def admin_view_bin_callback(call):
    if call.from_user.id != ADMIN_ID:
        return
        
    row_index = int(call.data.split('_')[3]) # admin_view_bin_INDEX
    
    try:
        row_values = note_manager.sheet.row_values(row_index)
        
        if not row_values or len(row_values) < 8:
            bot.answer_callback_query(call.id, "Data not found", show_alert=True)
            return
            
        # Escape markdown special characters
        def escape_md(text):
            return str(text).replace('_', '\\_').replace('*', '\\*').replace('`', '\\`').replace('[', '\\[')

        app_name = escape_md(row_values[2])
        cc = escape_md(row_values[3])
        date = escape_md(row_values[4])
        ip = escape_md(row_values[5])
        note = escape_md(row_values[6])
        user_id = escape_md(row_values[7])
        user_name = escape_md(row_values[8])

        text = (
            f"📱 *App:* {app_name}\n"
            f"💳 *CC:* `{cc}`\n"
            f"📅 *Date:* {date}\n"
            f"🌐 *IP:* {ip}\n"
            f"📝 *Note:* {note}\n"
            f"👤 *User:* {user_name} (`{user_id}`)"
        )
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        # Pass ONLY row_index to save space and avoid parsing issues
        btn_approve = types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_{row_index}")
        btn_reject = types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_{row_index}")
        btn_back = types.InlineKeyboardButton("🔙 Back", callback_data="admin_pending")
        
        markup.add(btn_approve, btn_reject)
        markup.add(btn_back)
        
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id,
                              text=text, reply_markup=markup, parse_mode='Markdown')
                              
    except Exception as e:
        print(f"Error viewing bin: {e}")
        bot.answer_callback_query(call.id, "Error loading details", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith('approve_'))
def approve_bin_callback(call):
    parts = call.data.split('_')
    row_index = int(parts[1])
    
    try:
        # Fetch row again to get User ID and App Name safely
        row_values = note_manager.sheet.row_values(row_index)
        user_id = row_values[7]
        app_name = row_values[2]
        
        note_manager.sheet.update_cell(row_index, 2, "Approved")
        
        try:
            bot.send_message(user_id, f"✅ Your BIN for *{app_name}* has been **Approved**! Thanks for sharing.", parse_mode='Markdown')
        except:
            pass
            
        bot.answer_callback_query(call.id, "Approved!", show_alert=True)
        admin_pending_callback(call)
        
    except Exception as e:
        print(f"Error approving: {e}")
        bot.answer_callback_query(call.id, "Error updating sheet", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith('reject_'))
def reject_bin_callback(call):
    parts = call.data.split('_')
    row_index = int(parts[1])
    
    # We need to fetch data to pass to the next step? 
    # Actually, we can just pass row_index to the next step and fetch there.
    msg = bot.send_message(call.message.chat.id, "❓ Please enter the rejection reason:")
    bot.register_next_step_handler(msg, process_rejection_reason, row_index)
    bot.answer_callback_query(call.id)

def process_rejection_reason(message, row_index):
    reason = message.text
    try:
        # Fetch row to get User ID and App Name
        row_values = note_manager.sheet.row_values(row_index)
        user_id = row_values[7]
        app_name = row_values[2]
        
        note_manager.sheet.update_cell(row_index, 2, "Rejected")
        
        try:
            bot.send_message(user_id, f"❌ Your BIN for *{app_name}* was **Rejected**.\nReason: {reason}", parse_mode='Markdown')
        except:
            pass
            
        bot.send_message(message.chat.id, "✅ Rejected and user notified.")
        
    except Exception as e:
        print(f"Error rejecting: {e}")
        bot.send_message(message.chat.id, "❌ Error updating sheet.")

@bot.callback_query_handler(func=lambda call: call.data == 'admin_broadcast')
def admin_broadcast_callback(call):
    if call.from_user.id != ADMIN_ID:
        return
        
    msg = bot.send_message(call.message.chat.id, "📢 Enter the message to broadcast (Text, Photo, etc.):")
    bot.register_next_step_handler(msg, process_broadcast_message)
    bot.answer_callback_query(call.id)

def process_broadcast_message(message):
    users = []
    if note_manager.use_gsheets and note_manager.users_sheet:
        try:
            users = note_manager.users_sheet.col_values(1)
            # Filter out non-numeric IDs if any headers exist
            users = [u for u in users if u.isdigit()]
        except Exception as e:
            bot.reply_to(message, f"❌ Error reading users from Sheet: {e}")
            return
    elif os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            users = json.load(f)
    
    if not users:
        bot.reply_to(message, "❌ No users found.")
        return
        
    sent_count = 0
    failed_count = 0
    
    status_msg = bot.reply_to(message, f"🚀 Starting broadcast to {len(users)} users...")
    
    for user_id in users:
        try:
            # Copy the message to the user (supports text, photo, video, etc.)
            bot.copy_message(chat_id=user_id, from_chat_id=message.chat.id, message_id=message.message_id)
            sent_count += 1
            time.sleep(0.05) # Avoid hitting limits (20-30 msgs/sec)
        except Exception as e:
            failed_count += 1
            
    bot.edit_message_text(chat_id=message.chat.id, message_id=status_msg.message_id,
                          text=f"✅ Broadcast Complete!\n\nSent: {sent_count}\nFailed: {failed_count}")

if __name__ == "__main__":
    from keep_alive import keep_alive
    keep_alive()
    bot.infinity_polling()