import json
import random
import requests
from urllib.parse import quote_plus

is_waiting_for_reaction = False
is_waiting_for_answer = False


def change_global(number: int, boole: str):
    global is_waiting_for_answer
    global is_waiting_for_reaction
    if number == 1:
        if boole == "True":
            is_waiting_for_answer = True
        elif boole == "False":
            is_waiting_for_answer = False
        else:
            return "Error"
    elif number == 2:
        if boole == "True":
            is_waiting_for_reaction = True
        elif boole == "False":
            is_waiting_for_reaction = False
        else:
            return "Error"
    else:
        return "Error"


def read_from_json(file_name):
    with open(f"files/{file_name}.json", 'r', encoding='utf-8') as file:
        data = json.load(file)
    return data


def rewrite(file_name, new_item, new_key):
    with open(f"files/{file_name}.json", 'r', encoding='utf-8') as file:
        data = json.load(file)

    data[str(new_key)] = str(new_item)

    with open(f"files/{file_name}.json", 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

def search_net(query):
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

    return "К сожалению, не удалось найти точный ответ на ваш вопрос. Попробуйте переформулировать запрос."
def analyze(user_input):
    asks = read_from_json("asks")
    byes = read_from_json("byes")
    greet = read_from_json("greetings")
    react = read_from_json("reactions")
    themes = read_from_json("themes")
    args = read_from_json("simple_args")
    bot_asks = read_from_json("bot_asks")

    user_lower = user_input.lower()

    for x in args:
        user_lower = user_lower.replace(x, '')
        user_lower = user_lower.strip()

    # Проверяем, содержит ли пользовательский ввод любое приветствие из списка
    contains_greeting = any(greeting in user_lower for greeting in greet)

    # Проверяем, содержит ли пользовательский ввод любое прощание из списка
    contains_bye = any(bye in user_lower for bye in byes)

    if not is_waiting_for_answer and not is_waiting_for_reaction and "?" in user_lower:
        user_lower_asks = user_lower.replace("?", "")
        user_lower_asks = user_lower_asks.rstrip().lstrip().strip()

        if user_lower_asks in asks.keys():
            if random.random() < 0.5:
                if random.random() < 1:  # Костыль
                    final = random.choice(asks[user_lower_asks])
                    change_global(1, "True")
                    return final + " and you?"
                else:
                    if random.random() < 0.8:
                        final = random.choice(asks[user_lower_asks]) + f"\n{random.choice(bot_asks)}?"
                        change_global(2, "True")
                        return final
                    else:
                        final = random.choice(asks[user_lower_asks])
                        return final
            else:
                if random.random() < 0.8:
                    final = random.choice(asks[user_lower_asks]) + f"\n{random.choice(bot_asks)}?"
                    change_global(2, "True")
                    return final
                else:
                    final = random.choice(asks[user_lower_asks])
                    return final
        else:
            f = search_net(user_lower)
            words = f.split()
            if len(words) > 30:
                f = ' '.join(words[:30]) + '...'
            final = f
            return final

    elif not is_waiting_for_answer and not is_waiting_for_reaction and contains_greeting:
        list_ = [". How are you?", ". How are you today?", ". How are you now?", ". Whats up?"]
        if random.random() < 0.8:
            final = random.choice(greet)
            change_global(1, "True")
            return final + f"{random.choice(list_)}"
        else:
            if random.random() < 0.5:
                final = random.choice(greet) + f"\n{random.choice(bot_asks)}?"
                change_global(2, "True")
                return final
            else:
                final = random.choice(greet)
                return final

    elif not is_waiting_for_answer and not is_waiting_for_reaction and contains_bye:
        if random.random() < 0.7:
            final = random.choice(byes) + random.choice([" boy (or girl)", " :)", " guy", " bro"])
            return final
        else:
            final = random.choice(byes)
            return final

    elif is_waiting_for_answer:
        list_ = ["Sorry I was off for last 5 seconds :(", "My admin was so lazy that he isnt done that",
                 "I dont know :("]
        if "and you" in user_lower:
            if random.random() < 0.7:
                final = random.choice(list_) + f"\n{random.choice(bot_asks)}?"
                return final
            else:
                final = random.choice(list_)
                change_global(1, "False")
                return final
        else:
            if random.random() < 0.75:
                final = random.choice(react) + f"\n{random.choice(bot_asks)}?"
                return final
            else:
                final = random.choice(react)
                change_global(1, "False")
                return final

    elif is_waiting_for_reaction:
        if random.random() < 0.75:
            final = random.choice(react) + f"\n{random.choice(bot_asks)}?"
            change_global(1, "True")
            change_global(2, "False")
            return final
        else:
            final = random.choice(react)
            change_global(2, "False")
            return final
    else:
        return "(SYS): Invalid request. Please Try again"


def cycle():
    user = input("User: ")
    result = analyze(user)
    print(f"Bot: {result}")

if __name__ == "__main__":
   while True:
        cycle()

