#!/usr/bin/env python3
"""
markov_jokes.py

Скрипт читает текстовый файл с анекдотами, разделёнными символом ';',
строит словную марковскую модель порядка N и генерирует новые анекдоты.

Пример:
    python markov_jokes.py --input jokes.txt --order 2 --count 10 --max_words 80

Только стандартные библиотеки Python используются.
"""

import argparse
import random
import re
import sys
from collections import defaultdict, deque
from typing import List, Tuple, Dict

START = "__START__"
END = "__END__"


def tokenize(text: str) -> List[str]:
    """
    Токенизация: отделяем слова и отдельную пунктуацию.
    Возвращает список токенов.
    """
    # Разделяем на слова и отдельные знаки препинания
    tokens = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
    return tokens


def build_markov_model(sentences: List[str], order: int = 2) -> Dict[Tuple[str, ...], List[str]]:
    """
    Построить модель: отображение состояния (tuple последних `order` токенов)
    -> список возможных следующих токенов (для случайного выбора).
    """
    if order < 1:
        raise ValueError("order must be >= 1")

    model = defaultdict(list)

    for s in sentences:
        s = s.strip()
        if not s:
            continue
        tokens = tokenize(s)
        # добавим START * order и END
        state = deque([START] * order, maxlen=order)
        for tok in tokens:
            model[tuple(state)].append(tok)
            state.append(tok)
        # после окончания предложения добавляем переход в END
        model[tuple(state)].append(END)

    return model


def generate_from_model(model: Dict[Tuple[str, ...], List[str]], order: int = 2,
                        max_words: int = 100) -> str:
    """
    Сгенерировать одну последовательность (анекдот) на основе модели.
    Останавливаемся при достижении токена END или max_words.
    """
    state = deque([START] * order, maxlen=order)
    output_tokens = []
    for _ in range(max_words):
        choices = model.get(tuple(state))
        if not choices:
            # нет исходящих — останавливаемся
            break
        next_tok = random.choice(choices)
        if next_tok == END:
            break
        output_tokens.append(next_tok)
        state.append(next_tok)

    # собираем обратно в строку: аккуратно со склеиванием пунктуации
    text = detokenize(output_tokens)
    return text


def detokenize(tokens: List[str]) -> str:
    """
    Простая детокенизация: ставим пробел перед словом, но не перед знаками препинания.
    Предполагается, что знаки препинания лежат в отдельных токенах (как при tokenize).
    """
    if not tokens:
        return ""
    parts = []
    for i, t in enumerate(tokens):
        if i == 0:
            parts.append(t)
        else:
            # если токен — пунктуация (например .,!?;:), не добавляем пробел перед ним
            if re.match(r"^[^\w\s]$", t, flags=re.UNICODE):
                parts[-1] = parts[-1] + t  # примыкаем к предыдущему
            else:
                parts.append(" " + t)
    return "".join(parts)


def read_jokes_from_file(path: str) -> List[str]:
    """
    Считать файл и разбить по ';' (разделитель анекдотов).
    Убираем пустые фрагменты.
    """
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    # Разбиваем по ';'
    parts = [p.strip() for p in text.split(";")]
    # Отбрасываем пустые
    return [p for p in parts if p]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate jokes using Markov chains (word-level).")
    parser.add_argument("--input", "-i", required=True, help="Input txt file with jokes separated by ';'")
    parser.add_argument("--order", "-k", type=int, default=2, help="Order of Markov chain (default 2)")
    parser.add_argument("--count", "-c", type=int, default=5, help="How many jokes to generate (default 5)")
    parser.add_argument("--max-words", "-m", type=int, default=80, help="Max words per generated joke")
    parser.add_argument("--seed", type=int, default=None, help="Random seed (optional)")
    args = parser.parse_args(argv)

    if args.seed is not None:
        random.seed(args.seed)

    try:
        jokes = read_jokes_from_file(args.input)
    except FileNotFoundError:
        print("Input file not found:", args.input, file=sys.stderr)
        sys.exit(1)

    if not jokes:
        print("No jokes found in input file.", file=sys.stderr)
        sys.exit(1)

    model = build_markov_model(jokes, order=args.order)

    # Проверка: есть ли хотя бы одна стартовая запись в модели
    start_state = tuple([START] * args.order)
    if start_state not in model:
        # Возможно, слишком большой order — попробуем уменьшить автоматически до доступного
        available_orders = set(len(k) for k in model.keys())
        print(f"Warning: start state for order={args.order} not in model.", file=sys.stderr)
        # не выходим — попытаемся сгенерировать, начав с любого состояния
        fallback_state = next(iter(model.keys()))
        print("Using fallback starting state:", fallback_state, file=sys.stderr)
        # временно изменим модель так, чтобы start_state указывал на same outgoing as fallback
        model[start_state] = model[fallback_state]

    for i in range(args.count):
        gen = generate_from_model(model, order=args.order, max_words=args.max_words)
        print(f"--- Joke #{i+1} ---")
        print(gen)
        print()


if __name__ == "__main__":
    main()
