import requests
from bs4 import BeautifulSoup
import time
import random

class MortgageNewsParser:
    """Парсер новостей об ипотеке с РИА Новости"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })
        self.last_fetch_time = 0
        self.cached_news = []
    
    def get_mortgage_news(self, count=10):
        """Получает новости об ипотеке с кэшированием на 5 минут"""
        current_time = time.time()
        
        # Кэшируем на 5 минут, чтобы не грузить сайт
        if self.cached_news and (current_time - self.last_fetch_time) < 300:
            print("🔄 Использую кэшированные новости")
            return self.cached_news[:count]
        
        try:
            # Случайный выбор поискового запроса для разнообразия
            search_queries = [
                "ипотека",
                "ипотека ставки",
                "ипотека 2025",
                "льготная ипотека",
                "ипотека новости"
            ]
            
            query = random.choice(search_queries)
            timestamp = int(time.time())
            url = f"https://ria.ru/search/?query={query}&_={timestamp}"
            
            print(f"🌐 Запрос: '{query}' (ts: {timestamp})")
            
            # Случайная задержка
            time.sleep(random.uniform(0.5, 1.5))
            
            response = self.session.get(url, timeout=15)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f"❌ Ошибка HTTP: {response.status_code}")
                return self.cached_news[:count] if self.cached_news else []
            
            soup = BeautifulSoup(response.text, 'html.parser')
            news_items = []
            
            # Ищем карточки несколькими способами
            cards = soup.find_all('div', class_='list-item')
            if not cards:
                cards = soup.find_all('article')[:20]
            
            print(f"📊 Найдено карточек: {len(cards)}")
            
            for card in cards:
                news = self._parse_card(card)
                if news and self._is_relevant(news['title']):
                    # Проверяем уникальность
                    if not any(news['title'][:40] == n['title'][:40] for n in news_items):
                        news_items.append(news)
                        if len(news_items) >= 15:  # Собираем больше для разнообразия
                            break
            
            # Сохраняем в кэш
            self.cached_news = news_items
            self.last_fetch_time = current_time
            
            print(f"✅ В кэш сохранено: {len(news_items)} новостей")
            return news_items[:count]
            
        except Exception as e:
            print(f"⚠️ Ошибка парсера: {e}")
            return self.cached_news[:count] if self.cached_news else []
    
    def _parse_card(self, card):
        """Парсит новостную карточку"""
        try:
            # Заголовок
            title_elem = card.find('a', class_='list-item__title')
            if not title_elem:
                title_elem = card.find('h2') or card.find('h3') or card.find('a')
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            if len(title) < 15:
                return None
            
            # Ссылка
            link_elem = title_elem if title_elem.name == 'a' else card.find('a')
            if not link_elem or not link_elem.get('href'):
                return None
            
            href = link_elem['href']
            if href.startswith('/'):
                link = f"https://ria.ru{href}"
            elif href.startswith('http'):
                link = href
            else:
                link = f"https://ria.ru/{href}"
            
            # Время
            time_elem = card.find('div', class_='list-item__date')
            if not time_elem:
                time_elem = card.find('time') or card.find('span', class_='date')
            
            time_text = time_elem.get_text(strip=True) if time_elem else "Недавно"
            
            # Описание (только если есть и отличается)
            desc_elem = card.find('div', class_='list-item__content')
            description = ""
            if desc_elem:
                desc_text = desc_elem.get_text(strip=True)
                if desc_text and desc_text != title[:50] and len(desc_text) > 30:
                    description = desc_text[:120] + "..." if len(desc_text) > 120 else desc_text
            
            # Категория (определяем по словам)
            category = self._detect_category(title)
            
            return {
                'title': title,
                'link': link,
                'time': time_text,
                'description': description,
                'category': category
            }
            
        except Exception:
            return None
    
    def _is_relevant(self, text):
        """Проверяет релевантность новости"""
        if not text:
            return False
        
        text_lower = text.lower()
        relevant_words = ['ипотек', 'ипотечн', 'кредит', 'ставк', 'банк', 'заем', 'ипотека']
        spam_words = ['видео', 'фото', 'галерея', 'инфографика']
        
        # Проверяем на спам
        if any(word in text_lower for word in spam_words):
            return False
        
        # Проверяем релевантность
        return any(word in text_lower for word in relevant_words)
    
    def _detect_category(self, title):
        """Определяет категорию новости"""
        title_lower = title.lower()
        
        categories = {
            '🏠 Льготная ипотека': ['льготн', 'господдержк', 'семейн', 'военн'],
            '📈 Ставки': ['ставк', 'процент', 'снижен', 'повышен'],
            '🏦 Банки': ['банк', 'сбербанк', 'втб', 'газпромбанк'],
            '⚖️ Законодательство': ['закон', 'правительств', 'минфин', 'изменен'],
            '📊 Аналитика': ['аналитик', 'прогноз', 'эксперт', 'рынок'],
            '💰 Ипотека': ['ипотек']  # общая категория
        }
        
        for category, keywords in categories.items():
            if any(keyword in title_lower for keyword in keywords):
                return category
        
        return '📰 Новости'
    
    def format_news(self, news_list, category_filter=None):
        """Красиво форматирует новости"""
        if not news_list:
            return "📭 <b>Новости не найдены</b>\n\nПопробуйте позже."
        
        # Фильтруем по категории если нужно
        if category_filter:
            filtered_news = [n for n in news_list if n['category'] == category_filter]
            if not filtered_news:
                return f"📭 <b>Нет новостей в категории '{category_filter}'</b>"
            news_list = filtered_news
        
        result = "🏠 <b>НОВОСТИ ОБ ИПОТЕКЕ</b>\n\n"
        
        for i, news in enumerate(news_list[:8], 1):  # Показываем до 8 новостей
            # Эмодзи для категории
            result += f"{news['category']}\n"
            result += f"<b>{i}. {news['title']}</b>\n"
            
            if news['description']:
                result += f"<i>{news['description']}</i>\n"
            
            result += f"🕒 {news['time']}\n"
            result += f"🔗 <a href='{news['link']}'>Читать полностью</a>\n\n"
        
        result += f"📊 <i>Всего новостей: {len(news_list)}</i>"
        return result
    
    def get_categories(self, news_list):
        """Возвращает список доступных категорий"""
        categories = set()
        for news in news_list:
            categories.add(news['category'])
        return sorted(list(categories))