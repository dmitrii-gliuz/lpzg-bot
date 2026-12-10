import os

import requests

from lpzg.config_handlers import load_config
from lpzg.logger import logger
from lpzg.telegram_messages_builder import messages_generator


def notify_admin(message):
    """
    Sends a notification to the admin user
    :param message:
    :return:
    """
    config = load_config()
    admin_user_id = config['admin_user_id']
    send_message(message, admin_user_id)


def send_message(message, chat_id):
    """
    Sends a message to a Telegram channel
    :param message:
    :param chat_id:
    :return:
    """
    logger.info(f"Sending message to channel {chat_id}")
    config = load_config()
    bot_token = config['bot_token']
    url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
    data = {
        'chat_id': chat_id,
        'text': message,
        'parse_mode': 'HTML'
    }
    response = requests.post(url, data=data)
    if response.status_code == 200:
        print('Message sent successfully!\n')
        logger.info("Message sent successfully")
    else:
        logger.error(f"Failed to send message. Error code: {response.status_code}")


def parse_websites_and_send_messages(channel_id: str, move_start_date: bool = False):
    """
    Parses websites and sends messages to a Telegram channel
    :param move_start_date:
    :param channel_id:
    :return:
    """
    dates_and_messages = messages_generator(move_start_date)
    for date, message_text in dates_and_messages:
        print(date)
        logger.info(f"Sending message for {date}")
        send_message(message_text, channel_id)


def send_messages_from_files(channel_id: str):
    """
    Sends messages from files to a Telegram channel
    :param channel_id:
    :return:
    """
    if not os.path.exists("tg_messages"):
        logger.error("tg_messages directory does not exist. Please create files first.")
        print("Error: tg_messages directory does not exist. Please create files first.")
        return
    
    if not os.listdir("tg_messages"):
        logger.error("tg_messages directory is empty. Please create files first.")
        print("Error: tg_messages directory is empty. Please create files first.")
        return
    
    for file_name in os.listdir("tg_messages"):
        print(file_name)
        logger.info(f"Sending message from file {file_name}")
        with open(f"tg_messages/{file_name}", 'r', encoding='utf-8') as f:
            send_message(f.read(), channel_id)
