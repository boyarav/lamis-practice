"""Скачивает ленту заявок и пишет сводку в 07-autopilot/reports/<дата>.md."""
import json
import re
import time
import urllib.request
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

FEED_URL = (
    "https://lamis.badboyidrisov.workers.dev/practice/feed/"
    "c4e0bbc23d849b6e1b6caf7df14bd5b7/today.json"
)
REPORTS_DIR = Path(__file__).resolve().parent / "reports"


def norm(value):
    return str(value or "").strip().casefold()


def download(attempts=4):
    # Свой User-Agent: стандартный Python-urllib Cloudflare может отклонить.
    request = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "lamis-practice-autopilot/1.0", "Accept": "application/json"},
    )
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8-sig"), parse_float=Decimal)
        except (OSError, ValueError) as error:
            print(f"Попытка {attempt} из {attempts} не удалась: {error}")
            if attempt == attempts:
                raise
            time.sleep(5 * attempt)


def build_report(feed):
    unique = {}
    for item in feed["requests"]:
        unique.setdefault(item["id"], item)  # при повторе id остаётся первая запись
    requests = list(unique.values())

    done = sum(norm(r["status"]) == "выполнена" for r in requests)
    active = [r for r in requests if norm(r["status"]) != "отменена"]

    counts = Counter(norm(r["category"]) for r in active if norm(r["category"]))
    # Больше заявок - выше; при равенстве раньше по алфавиту (ё стоит рядом с е).
    top = min(counts, key=lambda c: (-counts[c], c.replace("ё", "е"), c), default="")
    # В списке категорий названия пишутся с одной заглавной: «Вывоз мусора».
    top = top[:1].upper() + top[1:]

    total = sum((Decimal(r["cost"]) for r in active if r.get("cost") is not None), Decimal(0))
    total = int(total.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    return (
        f"Дата: {feed['date']}\n"
        f"Всего заявок: {len(requests)}\n"
        f"Выполнено: {done}\n"
        f"Самая частая категория: {top}\n"
        f"Сумма расходов: {total} сум\n"
    )


def main():
    feed = download()
    date = feed["date"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise SystemExit(f"Неожиданная дата в ленте: {date!r}")
    report = build_report(feed)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"{date}.md").write_text(report, encoding="utf-8", newline="\n")
    print(report)


if __name__ == "__main__":
    main()
