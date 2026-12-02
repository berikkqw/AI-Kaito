"""Validate a user's normalized screen selection before creating an attachment."""
import math


def selection_rect(width, height, selection):
    values = [float(selection.get(key, default)) for key, default in
              (('x', 0), ('y', 0), ('width', 1), ('height', 1))]
    if not all(math.isfinite(value) for value in values):
        raise ValueError('invalid_selection')
    x, y, w, h = values
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1):
        raise ValueError('invalid_selection')
    left, top = int(x * width), int(y * height)
    right, bottom = min(width, math.ceil((x + w) * width)), min(height, math.ceil((y + h) * height))
    if right - left < 8 or bottom - top < 8:
        raise ValueError('invalid_selection')
    return left, top, right - left, bottom - top


def screen_prompt(operation, language):
    prompts = {
        'explain': ('Таңдалған экран бөлігін қазақша түсіндір. Көрініп тұрған деректерге ғана сүйен.',
                    'Объясни выделенную часть экрана по-русски. Используй только видимые данные.',
                    'Explain the selected screen area in English, using only what is visible.'),
        'translate': ('Таңдалған бөліктегі мәтінді қазақшаға аудар. Оқылмайтын мәтінді ойдан қоспа.',
                      'Переведи текст в выделенной области на русский. Не додумывай неразборчивый текст.',
                      'Translate the selected text into English. Do not invent unreadable text.'),
        'help': ('Таңдалған аумақты талда. Сұрақ немесе тест болса, жауабын беріп, қысқаша түсіндір. Басқа мазмұн болса, мағынасын және қажет шешімін түсіндір. Өздігінен әрекет жасама.',
                 'Проанализируй выделенную область. Если есть вопрос или тест, дай ответ и краткое объяснение. Для другого содержимого объясни смысл и предложи решение при необходимости. Ничего не выполняй автоматически.',
                 'Analyze the selected area. Answer any visible question or quiz and briefly explain why. For other content, explain its meaning and suggest a solution if needed. Do not execute actions automatically.'),
    }
    return prompts.get(operation, prompts['explain'])[{'kk': 0, 'ru': 1, 'en': 2}.get(language, 2)]
