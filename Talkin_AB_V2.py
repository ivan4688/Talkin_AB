import json
import random
import re
import requests
from urllib.parse import quote_plus


class ChatBot:
    def __init__(self):
        self.answer_theme = False
        self.last_quest = []
        self.is_waiting_for_answer = False
        self.is_waiting_for_reaction = False
        self.selected_theme = ""
        self.delay_x, self.delay_y = 4, 6
        self.theme_question_count = 0
        self.max_theme_questions = 0
        self.normal_chat_count = 0
        self.max_normal_chat = 0
        self.current_question = None
        self.is_in_theme_conversation = False  # Новый флаг для отслеживания тематического разговора

        # Загрузка всех данных при инициализации
        self.asks = self.read_from_json("asks")
        self.byes = self.read_from_json("byes")
        self.greetings = self.read_from_json("greetings")
        self.reactions = self.read_from_json("reactions")
        self.themes = self.read_from_json("themes")
        self.simple_args = self.read_from_json("simple_args")
        self.bot_asks = self.read_from_json("bot_asks")

    def read_from_json(self, file_name):
        try:
            with open(f"files/{file_name}.json", 'r', encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            print(f"Warning: File {file_name}.json not found!")
            return {}
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in {file_name}.json!")
            return {}

    def search_net(self, query):
        def get_duckduckgo_answer(query):
            try:
                url = f"https://api.duckduckgo.com/?q={quote_plus(query)}&format=json&no_html=1&skip_disambig=1"
                response = requests.get(url, timeout=8)
                response.raise_for_status()
                data = response.json()

                if data.get('Answer'):
                    return data['Answer']
                if data.get('AbstractText'):
                    return data['AbstractText']

                return None

            except Exception:
                return None

        def get_wikipedia_answer(query):
            try:
                search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={quote_plus(query)}&format=json&srlimit=1"
                search_response = requests.get(search_url, timeout=8)
                search_response.raise_for_status()
                search_data = search_response.json()

                search_results = search_data.get('query', {}).get('search', [])
                if not search_results:
                    return None

                page_id = search_results[0]['pageid']
                page_url = f"https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=true&explaintext=true&pageids={page_id}&format=json"

                page_response = requests.get(page_url, timeout=8)
                page_response.raise_for_status()
                page_data = page_response.json()

                page_info = page_data['query']['pages'][str(page_id)]
                extract = page_info.get('extract', '')

                if extract:
                    sentences = extract.split('. ')
                    return '. '.join(sentences[:2]) + '.' if len(sentences) > 1 else extract[:300] + '...'

                return None

            except Exception:
                return None

        def get_brave_search_answer(query):
            try:
                url = f"https://api.search.brave.com/res/v1/web/search?q={quote_plus(query)}&count=3"
                headers = {
                    'Accept': 'application/json',
                    'Accept-Encoding': 'gzip',
                    'X-Subscription-Token': 'FREE'
                }

                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
                data = response.json()

                if data.get('web', {}).get('results'):
                    first_result = data['web']['results'][0]
                    description = first_result.get('description', '')
                    if description:
                        return description

                return None

            except Exception:
                return None

        sources = [
            ('DuckDuckGo', get_duckduckgo_answer),
            ('Wikipedia', get_wikipedia_answer),
            ('Brave Search', get_brave_search_answer)
        ]

        for source_name, source_func in sources:
            try:
                answer = source_func(query)
                if answer and len(answer.strip()) > 10:
                    cleaned_answer = ' '.join(answer.split())
                    return f"{cleaned_answer} (Источник: {source_name})"

            except Exception:
                continue

        return f"What is {query}? Can you provide me more info... \n{random.choice(['My net was down for last 5 seconds', 'Hahahah I dont know everything', 'Try me?'])}"

    def analyze(self, user_input):
        user_lower = user_input.lower().strip()

        # Очистка от простых аргументов
        for arg in self.simple_args:
            user_lower = user_lower.replace(arg, '')
        user_lower = re.sub(r'\s+', ' ', user_lower).strip()

        # Проверка состояний - приоритет для тематического разговора
        if self.is_in_theme_conversation:
            return self.handle_theme_conversation(user_lower)
        elif self.is_waiting_for_answer:
            return self.handle_waiting_for_answer(user_lower)
        elif self.is_waiting_for_reaction:
            return self.handle_waiting_for_reaction()
        elif self.answer_theme:
            return self.handle_theme_response(user_lower)

        # Основная логика обработки
        if "?" in user_lower:
            return self.handle_question(user_lower)
        elif any(g in user_lower for g in self.greetings):
            return self.handle_greeting()
        elif any(b in user_lower for b in self.byes):
            return self.handle_goodbye()
        elif "let's talk about" in user_lower or "lets talk about" in user_lower:
            return self.handle_theme_request(user_lower)

        # Обычный разговор после темы
        if self.normal_chat_count > 0:
            self.normal_chat_count -= 1
            if self.normal_chat_count == 0:
                # После обычного разговора снова предлагаем тему
                return self.add_conversation_starter("")

        return "I'm not sure how to respond to that. Could you try rephrasing?"

    def handle_question(self, user_lower):
        clean_question = user_lower.replace("?", "").strip()

        if clean_question in self.asks:
            response = random.choice(self.asks[clean_question])
            return self.add_conversation_starter(response)
        else:
            # Если вопрос не найден локально, ищем в интернете
            net_result = self.search_net(clean_question)
            return self.add_conversation_starter(net_result)

    def handle_greeting(self):
        response = random.choice(self.greetings)
        if random.random() < 0.7:
            return self.add_conversation_starter(response)
        else:
            self.is_waiting_for_answer = True
            return response + random.choice([". How are you?", "! What's new?"])

    def handle_goodbye(self):
        response = random.choice(self.byes)
        if random.random() < 0.7:
            return response + random.choice([" :)", "!", " Have a nice day!"])
        return response

    def handle_theme_request(self, user_lower):
        theme_match = re.search(r"let'?s talk about (.+?)(?:\?|$)", user_lower)
        if theme_match:
            theme = theme_match.group(1).strip()
            if theme in self.themes:
                self.selected_theme = theme
                self.answer_theme = True
                return f"Would you like to talk about {theme}?"
        return "I'm not sure about that topic. Maybe choose another one?"

    def handle_theme_response(self, user_lower):
        if re.search(r"\byes\b", user_lower):
            if self.selected_theme and self.selected_theme in self.themes:
                # Начинаем тему: задаем первый вопрос
                self.is_in_theme_conversation = True
                self.answer_theme = False
                self.theme_question_count = 0
                self.max_theme_questions = random.randint(3, 5)  # 3-5 вопросов в теме
                return self.ask_theme_question()
        elif re.search(r"\bno\b", user_lower):
            self.answer_theme = False
            return "Okay, what would you like to talk about instead?"

        # Если ответ не распознан, продолжаем ждать ответа
        return "Sorry, I didn't understand. Please answer yes or no."

    def handle_theme_conversation(self, user_lower):
        # Обрабатываем ответ пользователя в тематическом разговоре
        if self.current_question and self.selected_theme in self.themes:
            # Выбираем случайный ответ на текущий вопрос
            answers = self.themes[self.selected_theme][self.current_question]
            response = random.choice(answers) if answers else "Interesting..."

            # Проверяем, нужно ли задавать следующий вопрос
            if self.theme_question_count < self.max_theme_questions:
                next_question = self.ask_theme_question()
                return f"{response}\n{next_question}"
            else:
                # Завершаем тематический разговор
                self.is_in_theme_conversation = False
                self.normal_chat_count = random.randint(2, 5)
                return f"{response}\nThat was an interesting discussion! Let's talk about something else now."

        # Если что-то пошло не так
        self.is_in_theme_conversation = False
        return "Let's change the topic."

    def ask_theme_question(self):
        if self.selected_theme in self.themes and self.theme_question_count < self.max_theme_questions:
            # Выбираем случайный вопрос из темы
            questions = list(self.themes[self.selected_theme].keys())
            if questions:
                question = random.choice(questions)
                self.current_question = question
                self.theme_question_count += 1
                return question

        # Если вопросы закончились или достигнут лимит
        self.is_in_theme_conversation = False
        self.normal_chat_count = random.randint(2, 5)
        return "That was an interesting discussion! Let's talk about something else now."

    def add_conversation_starter(self, base_response):
        if base_response and random.random() < 0.7:
            if self.themes and self.normal_chat_count == 0:
                theme = random.choice(list(self.themes.keys()))
                self.selected_theme = theme
                self.answer_theme = True
                return f"{base_response}\nWould you like to talk about {theme}?"
        return base_response or "I'm not sure how to respond to that."

    def handle_waiting_for_answer(self, user_input):
        self.is_waiting_for_answer = False
        response = random.choice(self.reactions) if self.reactions else "Interesting."
        if random.random() < 0.7 and self.bot_asks:
            self.is_waiting_for_reaction = True
            return f"{response}\n{random.choice(self.bot_asks)}?"
        return response

    def handle_waiting_for_reaction(self):
        self.is_waiting_for_reaction = False
        response = random.choice(self.reactions) if self.reactions else "Okay."
        if random.random() < 0.7 and self.bot_asks:
            self.is_waiting_for_answer = True
            return f"{response}\n{random.choice(self.bot_asks)}?"
        return response

    def run(self):
        print("ChatBot started! Type 'exit' to end conversation.")
        while True:
            try:
                user_input = input("User: ").strip()
                if user_input.lower() == 'exit':
                    print("Bot: Goodbye!")
                    break
                response = self.analyze(user_input)
                print(f"Bot: {response}")
            except KeyboardInterrupt:
                print("\nBot: Goodbye!")
                break
            except Exception as e:
                print(f"Bot: Sorry, I encountered an error: {str(e)}")


def rrun(user_request):
    try:
        if 'bot' not in globals():
            global bot
            bot = ChatBot()

        if user_request.lower().strip() == 'exit':
            return "Goodbye!"

        response = bot.analyze(user_request)
        return response

    except Exception as e:
        return f"Sorry, I encountered an error: {str(e)}"
if __name__ == "__main__":
    bot = ChatBot()
    bot.run()