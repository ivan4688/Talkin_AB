import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
import json

with open("tg_api.json", 'r') as file:
    token = json.load(file)
bot = telebot.TeleBot(token)


WHITE_LIST = ['VanYyOp', 'golikov_sergeyi']


chat_mode = {}

def check_user(username):
    return username in WHITE_LIST

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton('Проверить 🔎'))
    bot.send_message(message.chat.id, "Нажмите Проверить...", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == 'Проверить 🔎')
def check_access(message):
    username = message.from_user.username
    if username and check_user(username):
        show_main_menu(message.chat.id)
    else:
        bot.send_message(message.chat.id, "Извините, вам сюда нельзя, напишите @VanYyOp")

def show_main_menu(chat_id):
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton('Чат 💻'))
    markup.add(KeyboardButton('Тех. Поддержка 📢'), KeyboardButton('FAQ 📔'))
    bot.send_message(chat_id, "Доступ разрешен. Выберите опцию:", reply_markup=markup)

# Обработчики кнопок меню
@bot.message_handler(func=lambda message: message.text == 'Тех. Поддержка 📢')
def support(message):
    bot.send_message(message.chat.id, "Напишите @VanYyOp")

@bot.message_handler(func=lambda message: message.text == 'FAQ 📔')
def faq(message):
    bot.send_message(message.chat.id, "Скоро...")

@bot.message_handler(func=lambda message: message.text == 'Чат 💻')
def start_chat(message):
    chat_mode[message.chat.id] = True
    bot.send_message(message.chat.id, "Режим чата активирован. Отправляйте сообщения. Для выхода используйте /stop")

@bot.message_handler(commands=['stop'])
def stop_chat(message):
    chat_mode[message.chat.id] = False
    bot.send_message(message.chat.id, "Режим чата деактивирован")

@bot.message_handler(func=lambda message: chat_mode.get(message.chat.id, False))
def handle_chat(message):
    from Talkin_AB_V2 import rrun                       # from main import analyze          |  if you use model Talkin_AB_V1
    response = rrun(message.text)                       # response = analyze(message.text)  |
    bot.send_message(message.chat.id, response)

if __name__ == '__main__':
    bot.polling(none_stop=True)