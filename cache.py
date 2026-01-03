import json
import os
from datetime import datetime

class NewsCache:
    """Простой кэш для запоминания показанных новостей"""
    
    def __init__(self, cache_file="news_cache.json"):
        self.cache_file = cache_file
        self.data = self._load_cache()
        
        # Гарантируем правильную структуру
        if 'shown_news' not in self.data:
            self.data['shown_news'] = {}
        if 'statistics' not in self.data:
            self.data['statistics'] = {
                'total_requests': 0,
                'total_shown': 0,
                'users': {}
            }
    
    def _load_cache(self):
        """Загружает кэш из файла"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Конвертируем ключи пользователей в строки для consistency
                    if 'shown_news' in data:
                        data['shown_news'] = {str(k): v for k, v in data['shown_news'].items()}
                    if 'statistics' in data and 'users' in data['statistics']:
                        data['statistics']['users'] = {str(k): v for k, v in data['statistics']['users'].items()}
                    
                    return data
            except Exception as e:
                print(f"⚠️ Ошибка загрузки кэша: {e}")
        
        # Возвращаем пустую структуру
        return {
            'shown_news': {},
            'statistics': {
                'total_requests': 0,
                'total_shown': 0,
                'users': {}
            }
        }
    
    def _save_cache(self):
        """Сохраняет кэш в файл"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ Ошибка сохранения кэша: {e}")
    
    def add_shown_news(self, user_id: int, news_items: list):
        """Добавляет показанные новости в кэш"""
        user_id_str = str(user_id)
        
        # Инициализируем если нужно
        if user_id_str not in self.data['shown_news']:
            self.data['shown_news'][user_id_str] = []
        
        # Обновляем статистику
        self.data['statistics']['total_requests'] += 1
        self.data['statistics']['total_shown'] += len(news_items)
        
        if user_id_str not in self.data['statistics']['users']:
            self.data['statistics']['users'][user_id_str] = {
                'requests': 0,
                'shown': 0,
                'first_seen': datetime.now().isoformat()
            }
        
        self.data['statistics']['users'][user_id_str]['requests'] += 1
        self.data['statistics']['users'][user_id_str]['shown'] += len(news_items)
        
        # Добавляем заголовки
        for news in news_items:
            if isinstance(news, dict) and 'title' in news:
                title_key = news['title'][:50].strip()
                if title_key not in self.data['shown_news'][user_id_str]:
                    self.data['shown_news'][user_id_str].append(title_key)
        
        # Ограничиваем историю
        if len(self.data['shown_news'][user_id_str]) > 50:
            self.data['shown_news'][user_id_str] = self.data['shown_news'][user_id_str][-50:]
        
        self._save_cache()
    
    def get_new_news(self, user_id: int, all_news: list):
        """Возвращает только новые новости"""
        user_id_str = str(user_id)
        
        if user_id_str not in self.data['shown_news']:
            return all_news
        
        shown_titles = self.data['shown_news'][user_id_str]
        new_news = []
        
        for news in all_news:
            if isinstance(news, dict) and 'title' in news:
                title_key = news['title'][:50].strip()
                if title_key not in shown_titles:
                    new_news.append(news)
        
        return new_news
    
    def clear_history(self, user_id: int):
        """Очищает историю пользователя"""
        user_id_str = str(user_id)
        
        if user_id_str in self.data['shown_news']:
            del self.data['shown_news'][user_id_str]
            self._save_cache()
            return True
        
        return False
    
    def get_statistics(self, user_id: int = None):
        """Возвращает статистику"""
        stats = self.data['statistics']
        
        if user_id:
            user_id_str = str(user_id)
            user_stats = stats['users'].get(user_id_str, {})
            return {
                'user_requests': user_stats.get('requests', 0),
                'user_shown': user_stats.get('shown', 0),
                'total_requests': stats['total_requests'],
                'total_shown': stats['total_shown'],
                'total_users': len(stats['users'])
            }
        
        return stats
    
    def get_user_history_size(self, user_id: int):
        """Возвращает размер истории пользователя"""
        user_id_str = str(user_id)
        return len(self.data['shown_news'].get(user_id_str, []))