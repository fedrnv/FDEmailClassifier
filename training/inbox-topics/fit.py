# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Fit the compact topic model on original synthetic scenario language."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path

SCHEMA = "fdec-compact-topics/v1"
DESCRIPTION = (
    b"fdec-compact-topics/v1:unicode-alphanumeric-lowercase:"
    b"binary-word-per-field:subject-x2:single-topic-or-abstain"
)

# Topic examples written for this model. No acquired corpora or mailbox data.
TRAIN = {
    "work": (
        "project deadline agenda", "team meeting schedule", "manager quarterly roadmap",
        "colleague review presentation", "sprint deployment stakeholder",
        "рабочий проект сроки", "команда совещание план", "коллеги отчёт презентация",
        "руководитель рабочая встреча задачи", "обсуждение спринта заказчик",
    ),
    "personal": (
        "family dinner parents", "birthday sister brother", "grandmother weekend visit",
        "family reunion cousins", "dad mom home recipes",
        "семья ужин родители", "день рождения сестра брат", "бабушка выходные гости",
        "семейный вечер родственники", "папа мама домашний рецепт",
    ),
    "finance": (
        "invoice payment bank transfer", "credit statement account balance",
        "tax deduction receipt reimbursement", "currency exchange deposit",
        "mortgage installment banking", "счёт оплата банковский платёж",
        "налог вычет декларация", "выписка остаток счёт кредит",
        "перевод средства депозит", "ипотека взнос банк",
    ),
    "shopping": (
        "order shipment package delivery", "purchase return refund store",
        "checkout cart merchandise", "tracking parcel shipped", "warehouse dispatch retailer",
        "заказ доставка посылка", "магазин покупка возврат", "товар корзина",
        "курьер склад отправление", "отслеживание посылки магазин",
    ),
    "travel": (
        "flight boarding airport departure", "hotel reservation checkin accommodation",
        "airline itinerary luggage", "train rail tickets station", "passport visa journey",
        "рейс посадка аэропорт вылет", "гостиница бронь заселение",
        "поезд билет станция", "паспорт виза путешествие", "авиакомпания багаж маршрут",
    ),
    "social": (
        "friend request profile follow", "tagged photo group community", "social media reaction",
        "connection follower post comment", "club meetup invitation event",
        "друг запрос профиль подписка", "фото отметка группа сообщество",
        "социальная сеть реакция", "подписчик пост комментарий", "клуб встреча мероприятие",
    ),
    "newsletters": (
        "weekly newsletter digest edition", "editorial roundup subscriber",
        "monthly bulletin publication", "articles headlines reading issue",
        "editor update journal excerpts", "рассылка дайджест выпуск",
        "редакция обзор подписчики", "ежемесячный бюллетень публикация",
        "статьи новости подборка", "редактор журнал материалы",
    ),
    "marketing": (
        "promotion coupon sale discount", "offer savings limited deal", "exclusive voucher campaign",
        "advertisement special promotion", "promo upgrade sale",
        "акция скидка распродажа", "купон предложение экономия", "реклама кампания бонус",
        "промокод скидка подарок", "ограниченное предложение акция",
    ),
    "education": (
        "course assignment classroom deadline", "professor semester lecture",
        "student homework syllabus", "school enrollment tuition", "exam grade university",
        "курс задание урок", "преподаватель семестр лекция", "студент домашнее расписание",
        "школа обучение поступление", "экзамен оценка университет",
    ),
    "health": (
        "doctor appointment clinic patient", "diagnosis medication treatment",
        "dentist checkup prescription", "hospital referral physician",
        "vaccination test laboratory", "врач запись клиника пациент",
        "диагноз лекарства лечение", "стоматолог осмотр рецепт",
        "больница направление терапевт", "вакцина анализ лаборатория",
    ),
    "legal": (
        "court hearing attorney deadline", "legal contract counsel documents",
        "lawsuit petition statute", "notary affidavit signature",
        "agreement compliance regulation", "суд заседание адвокат",
        "юрист договор документы", "иск заявление закон", "нотариус заверение подпись",
        "соглашение соответствие законодательство",
    ),
    "other": (
        "firmware version device maintenance", "utility meter service outage",
        "building elevator maintenance repair", "repository backup recovery task",
        "password login hardware diagnostic", "прошивка версия устройство",
        "счётчик коммунальные отключение", "лифт здание ремонт", "резервная копия восстановление",
        "пароль вход оборудование диагностика",
    ),
}


def words(text):
    """Match v1 feature tokenization for the authored languages."""
    token = []
    for char in text + " ":
        if char.isalnum():
            token.append(char)
        elif token:
            word = "".join(token).lower()
            if word.isalnum() and len(word.encode()) <= 48:
                yield word
            token.clear()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def fit():
    documents = [Counter(word for text in samples for word in set(words(text)))
                 for samples in TRAIN.values()]
    totals = sum(documents, Counter())
    examples = sum(map(len, TRAIN.values()))
    features = []
    for word, count in sorted(totals.items()):
        weights = []
        for samples, stats in zip(TRAIN.values(), documents):
            positive = (stats[word] + 0.25) / (len(samples) + 0.5)
            negative = (count - stats[word] + 0.25) / (examples - len(samples) + 0.5)
            weights.append(round(100 * max(0.0, math.log(positive / negative))))
        if any(weights):
            features.append([word, weights])
    return encoded({
        "schema": SCHEMA, "labels": list(TRAIN), "features": features,
        "minimum_score": 500, "minimum_margin": 200,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.write_bytes(fit())


if __name__ == "__main__":
    main()
