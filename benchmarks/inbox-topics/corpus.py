# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
"""Fixed independent invented Inbox scenarios. No mailbox-derived examples."""

HELD_OUT = {
    "work": (
        ("Quarterly roadmap blocked", "The stakeholder moved the project deadline."),
        ("Monday team meeting", "Please add the deployment review to our agenda."),
        ("Сроки и задачи", "Коллеги, руководитель перенёс рабочую встречу."),
        ("Коллеги, совещание", "Команда проверит проект и согласует план."),
    ),
    "personal": (
        ("Surprise birthday dinner", "My sister invited our cousins to the family reunion."),
        ("Visit with grandmother", "Dad and mom can visit this weekend."),
        ("Ужин и гости", "Семья отмечает день рождения, родители уже дома."),
        ("Семейный вечер", "Сестра и брат навестят бабушку в выходные."),
    ),
    "finance": (
        ("Deposit and bank transfer", "The account balance shows the credit in the statement."),
        ("Invoice reimbursement", "Include the receipt so the payment can be processed."),
        ("Налог и вычет", "Заполните декларацию, приложив банковский счёт."),
        ("Перевод средств", "Банк отразит платёж за ипотеку в выписке."),
    ),
    "shopping": (
        ("Package shipment", "The store sent tracking for your order and the parcel is in transit."),
        ("Return at checkout", "The retailer issued a refund for the merchandise."),
        ("Возврат и доставка", "Магазин оформил возврат за товар и обновил заказ."),
        ("Посылка и курьер", "Склад подтвердил отправление."),
    ),
    "travel": (
        ("Boarding and airport departure", "The airline updated your itinerary and luggage allowance."),
        ("Rail trip changes", "Your train tickets are valid from the new station."),
        ("Гостиница и заселение", "Бронь подтверждена, для регистрации нужен паспорт."),
        ("Билет и рейс", "Аэропорт изменил время, посадка начнётся позже."),
    ),
    "social": (
        ("Friend request arrived", "Open the profile to see the tagged photo from the group."),
        ("New follower", "Someone left a reaction and a comment under your post."),
        ("Новый запрос в группу", "Друг разместил комментарий на фото."),
        ("Отметка в профиле", "В сообщество добавился подписчик."),
    ),
    "newsletters": (
        ("Monthly bulletin", "A new issue collects the latest articles and editorial highlights."),
        ("Weekly digest and headlines", "This edition is ready for reading."),
        ("Новый выпуск и статьи", "Редакция собрала новости для ежемесячной подборки."),
        ("Дайджест и публикация", "Редактор передал материалы в журнал."),
    ),
    "marketing": (
        ("Exclusive voucher available", "Use the coupon before the limited sale ends."),
        ("Promotion this weekend", "The offer includes an upgrade and an extra discount."),
        ("Акция и подарок", "Введите промокод, чтобы получить скидку."),
        ("Распродажа и купон", "Предложение действительно только сегодня."),
    ),
    "education": (
        ("Semester lecture starts soon", "The professor updated the syllabus and assignment."),
        ("Enrollment and exam", "The school posted the grade and tuition instructions."),
        ("Оценка за экзамен", "Преподаватель университета опубликовал итог за семестр."),
        ("Домашнее задание", "Школа изменила расписание уроков и курс обучения."),
    ),
    "health": (
        ("Clinic referral", "The doctor moved your appointment after reviewing the laboratory test."),
        ("Prescription update", "The physician changed the medication and treatment plan."),
        ("Запись к врачу", "Клиника перенесла осмотр, больница прислала направление."),
        ("Анализ из лаборатории", "Врач обновит диагноз и лечение после консультации."),
    ),
    "legal": (
        ("Attorney and court hearing", "Counsel supplied the petition and supporting documents."),
        ("Agreement review", "The notary needs the signature before the contract can be filed."),
        ("Иск и заседание", "Адвокат передал заявление и документы в суд."),
        ("Подпись и заверение", "Юрист подготовил договор и направил его нотариусу."),
    ),
    "other": (
        ("New firmware and hardware", "The device needs maintenance before the next login."),
        ("Building maintenance", "The elevator repair is scheduled around the utility outage."),
        ("Прошивка и оборудование", "Устройство требует диагностику и новую версию."),
        ("Ремонт лифта", "Здание уведомило об отключении и проверке счётчика."),
    ),
}

UNCLEAR = (
    ("One small thing", "Could you let me know when you have a minute?"),
    ("As discussed", "This should be fine. Thanks."),
    ("Короткий вопрос", "Можешь посмотреть, когда будет время?"),
    ("Просто уточняю", "Дай знать, когда будет удобно."),
)


def corpus():
    cases = []
    for topic, scenarios in HELD_OUT.items():
        for index, (subject, body) in enumerate(scenarios):
            html = index in (1, 3)
            if html:
                body = f"<html><body><p>{body}</p><script>hidden</script></body></html>"
            if index == 2:
                body += "\n" + ("— Пожалуйста, см. ниже. / See below.\n" * 280)
            cases.append({
                "id": f"{topic}-{index + 1}", "expected": topic,
                "subject": subject, "body": body, "html": html,
            })
    for index, (subject, body) in enumerate(UNCLEAR, 1):
        cases.append({
            "id": f"unclear-{index}", "expected": None,
            "subject": subject, "body": body, "html": False,
        })
    # Interleave rather than paying the same cold-path costs per topic block.
    return sorted(cases, key=lambda case: (case["id"][-1], case["id"]))
