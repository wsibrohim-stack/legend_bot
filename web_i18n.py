# -*- coding: utf-8 -*-
"""Tekshiruv sayti uchun uch til: yangi o'zbek (lotin), rus va ingliz."""
from __future__ import annotations

DEFAULT_LANG = "uz"
LANGS = ("uz", "ru", "en")
LANG_LABELS = {"uz": "UZB", "ru": "RUS", "en": "ING"}
LANG_NAMES = {"uz": "Oʻzbekcha", "ru": "Русский", "en": "English"}

TEXT: dict[str, dict[str, str]] = {
    "uz": {
        "meta_description": "Meros Bilim sertifikatlarini rasmiy tekshirish xizmati.",
        "home_aria": "Meros Bilim bosh sahifasi",
        "logo_alt": "Meros Bilim logotipi",
        "brand_tag": "TEST • OʻRGAN • YUT",
        "lang_aria": "Sayt tili",
        "footer_service": "Meros Bilim · Rasmiy sertifikat tekshirish xizmati",
        # Bosh sahifa
        "landing_title": "Sertifikatni tasdiqlash — Meros Bilim",
        "eyebrow": "RASMIY TEKSHIRUV",
        "h1": "Sertifikatni <em>tasdiqlang</em>",
        "lead": (
            "Meros Bilim tomonidan berilgan sertifikatning haqiqiyligini tekshiring. "
            "Sertifikatdagi kodni kiriting yoki QR kodni skanerlang."
        ),
        "code_label": "Sertifikat kodi",
        "submit": "Tekshirish",
        "hint": (
            "Kodni katta yoki kichik harflarda kiriting — chiziqchalar avtomatik qoʻshiladi. "
            "Kod sertifikatning chap pastki qismida."
        ),
        "security_note": "Toʻliq maʼlumot faqat toʻgʻri sertifikat kodi yoki QR kod orqali ochiladi.",
        "info_aria": "Tekshiruv imkoniyatlari",
        "card1_title": "Haqiqiylik",
        "card1_text": "Sertifikat Meros Bilim rasmiy bazasida roʻyxatda borligini tasdiqlaydi.",
        "card2_title": "Sabab va sana",
        "card2_text": "Qaysi fan, qanday natija bilan va qachon berilgani koʻrsatiladi.",
        "card3_title": "Tezkor QR",
        "card3_text": "Telefon kamerasi bilan QR kodni skanerlash orqali darhol tekshiring.",
        # Natija sahifasi
        "result_title": "Sertifikat tasdiqlandi — Meros Bilim",
        "result_badge": "RASMIY SERTIFIKAT",
        "holder_kicker": "Sertifikat egasi",
        "result_lead": "Ushbu sertifikat Meros Bilim boti (@legend_917_bot) orqali berilgan rasmiy sertifikat.",
        "reason_label": "Nima uchun berilgan",
        "detail_subject": "Fan",
        "detail_score": "Natija",
        "score_detail": "({correct}/{total} toʻgʻri javob)",
        "detail_date": "Berilgan sana",
        "date_timezone": "Oʻzbekiston vaqti",
        "detail_number": "Sertifikat raqami",
        "detail_status": "Holati",
        "status_value": "Rasmiy sertifikat",
        "back_other": "Boshqa sertifikatni tekshirish",
        "fineprint": (
            "Maʼlumotlar Meros Bilimning rasmiy bazasidan olindi. "
            "Sertifikat shu bot orqali berilganligi ushbu sahifa orqali tasdiqlanadi."
        ),
        # Xatolar
        "error_badge": "TEKSHIRUV NATIJASI",
        "back_home": "Bosh sahifaga qaytish",
        "rate_title": "Juda koʻp urinish",
        "rate_message": "Notoʻgʻri kod bir necha marta kiritildi. Iltimos, birozdan soʻng qayta urinib koʻring.",
        "rate_retry": "Xavfsizlik uchun bu manzildan tekshiruv vaqtincha cheklandi (10 daqiqa).",
        "missing_chars": "{n} ta harf kerak",
        "bad_format_title": "Kod formati notoʻgʻri",
        "bad_format_message": (
            "Sertifikat kodi MB-XXXXX-XXXXX koʻrinishida boʻlishi kerak. "
            "Kodni sertifikatning chap pastki qismidan topishingiz mumkin."
        ),
        "not_found_title": "Sertifikat topilmadi",
        "not_found_message": (
            "Bunday raqamli sertifikat Meros Bilim bazasida topilmadi. "
            "Kodni xatosiz kiritganingizni tekshirib, qayta urinib koʻring."
        ),
        "page404_title": "Sahifa topilmadi",
        "page404_message": (
            "Siz soʻragan sahifa mavjud emas. "
            "Sertifikatni tekshirish uchun bosh sahifaga qayting."
        ),
        # Fanlar, sabab va sana
        "unknown_name": "Nomaʼlum",
        "unknown_subject": "Nomaʼlum fan",
        "subject_ingliz": "Ingliz tili",
        "subject_dinshunoslik": "Dinshunoslik",
        "subject_random": "Aralash test",
        "reason_random": (
            "Ingliz tili va dinshunoslik fanlari boʻyicha aralash testni "
            "{percent}% natija bilan yakunlaganligi uchun berilgan."
        ),
        "reason_subject": "{subject} fanidan testni {percent}% natija bilan yakunlaganligi uchun berilgan.",
    },
    "ru": {
        "meta_description": "Официальная служба проверки сертификатов Meros Bilim.",
        "home_aria": "Главная страница Meros Bilim",
        "logo_alt": "Логотип Meros Bilim",
        "brand_tag": "ТЕСТ • УЧИСЬ • ПОБЕЖДАЙ",
        "lang_aria": "Язык сайта",
        "footer_service": "Meros Bilim · Официальная служба проверки сертификатов",
        # Главная
        "landing_title": "Подтверждение сертификата — Meros Bilim",
        "eyebrow": "ОФИЦИАЛЬНАЯ ПРОВЕРКА",
        "h1": "Подтвердите <em>сертификат</em>",
        "lead": (
            "Проверьте подлинность сертификата, выданного Meros Bilim. "
            "Введите код из сертификата или отсканируйте QR-код."
        ),
        "code_label": "Код сертификата",
        "submit": "Проверить",
        "hint": (
            "Вводите код заглавными или строчными буквами — дефисы добавятся автоматически. "
            "Код находится в левом нижнем углу сертификата."
        ),
        "security_note": (
            "Полная информация открывается только после ввода правильного кода "
            "сертификата или сканирования QR-кода."
        ),
        "info_aria": "Возможности проверки",
        "card1_title": "Подлинность",
        "card1_text": "Подтверждает наличие сертификата в официальной базе Meros Bilim.",
        "card2_title": "Основание и дата",
        "card2_text": "Показывает предмет, результат и дату выдачи сертификата.",
        "card3_title": "Быстрый QR",
        "card3_text": "Проверьте сертификат сразу, отсканировав QR-код камерой телефона.",
        # Результат
        "result_title": "Сертификат подтверждён — Meros Bilim",
        "result_badge": "ОФИЦИАЛЬНЫЙ СЕРТИФИКАТ",
        "holder_kicker": "Владелец сертификата",
        "result_lead": "Настоящий сертификат официально выдан через бота Meros Bilim (@legend_917_bot).",
        "reason_label": "За что выдан",
        "detail_subject": "Предмет",
        "detail_score": "Результат",
        "score_detail": "({correct}/{total} правильных ответов)",
        "detail_date": "Дата выдачи",
        "date_timezone": "время Узбекистана",
        "detail_number": "Номер сертификата",
        "detail_status": "Статус",
        "status_value": "Официальный сертификат",
        "back_other": "Проверить другой сертификат",
        "fineprint": (
            "Данные получены из официальной базы Meros Bilim. "
            "Эта страница подтверждает, что сертификат выдан через бота."
        ),
        # Ошибки
        "error_badge": "РЕЗУЛЬТАТ ПРОВЕРКИ",
        "back_home": "На главную",
        "rate_title": "Слишком много попыток",
        "rate_message": "Неверный код вводился несколько раз. Пожалуйста, попробуйте снова через некоторое время.",
        "rate_retry": "В целях безопасности проверка с этого адреса временно ограничена (10 минут).",
        "missing_chars": "Не хватает символов: {n}",
        "bad_format_title": "Неверный формат кода",
        "bad_format_message": (
            "Код сертификата должен быть в формате MB-XXXXX-XXXXX. "
            "Код указан в левом нижнем углу сертификата."
        ),
        "not_found_title": "Сертификат не найден",
        "not_found_message": (
            "Сертификат с таким номером не найден в базе Meros Bilim. "
            "Проверьте правильность ввода кода и попробуйте снова."
        ),
        "page404_title": "Страница не найдена",
        "page404_message": (
            "Запрошенная страница не существует. "
            "Чтобы проверить сертификат, вернитесь на главную страницу."
        ),
        # Предметы, причина и дата
        "unknown_name": "Неизвестно",
        "unknown_subject": "Неизвестный предмет",
        "subject_ingliz": "Английский язык",
        "subject_dinshunoslik": "Религиоведение",
        "subject_random": "Смешанный тест",
        "reason_random": (
            "Выдан за прохождение смешанного теста по английскому языку "
            "и религиоведению с результатом {percent}%."
        ),
        "reason_subject": "Выдан за прохождение теста по предмету «{subject}» с результатом {percent}%.",
    },
    "en": {
        "meta_description": "Official Meros Bilim certificate verification service.",
        "home_aria": "Meros Bilim home page",
        "logo_alt": "Meros Bilim logo",
        "brand_tag": "TEST • LEARN • WIN",
        "lang_aria": "Site language",
        "footer_service": "Meros Bilim · Official certificate verification service",
        # Home
        "landing_title": "Verify a certificate — Meros Bilim",
        "eyebrow": "OFFICIAL VERIFICATION",
        "h1": "Verify your <em>certificate</em>",
        "lead": (
            "Verify the authenticity of a certificate issued by Meros Bilim. "
            "Enter the code from the certificate or scan the QR code."
        ),
        "code_label": "Certificate code",
        "submit": "Verify",
        "hint": (
            "Enter the code in uppercase or lowercase — hyphens are added automatically. "
            "The code is in the bottom-left corner of the certificate."
        ),
        "security_note": (
            "Full details are shown only after entering the correct certificate code "
            "or scanning the QR code."
        ),
        "info_aria": "Verification features",
        "card1_title": "Authenticity",
        "card1_text": "Confirms that the certificate is registered in Meros Bilim's official database.",
        "card2_title": "Reason and date",
        "card2_text": "Shows the subject, score and date the certificate was issued.",
        "card3_title": "Instant QR",
        "card3_text": "Verify instantly by scanning the QR code with your phone camera.",
        # Result
        "result_title": "Certificate verified — Meros Bilim",
        "result_badge": "OFFICIAL CERTIFICATE",
        "holder_kicker": "Certificate holder",
        "result_lead": "This certificate was officially issued through the Meros Bilim bot (@legend_917_bot).",
        "reason_label": "Awarded for",
        "detail_subject": "Subject",
        "detail_score": "Score",
        "score_detail": "({correct}/{total} correct answers)",
        "detail_date": "Date issued",
        "date_timezone": "Uzbekistan time",
        "detail_number": "Certificate number",
        "detail_status": "Status",
        "status_value": "Official certificate",
        "back_other": "Verify another certificate",
        "fineprint": (
            "The details were retrieved from Meros Bilim's official database. "
            "This page confirms that the certificate was issued through the bot."
        ),
        # Errors
        "error_badge": "VERIFICATION RESULT",
        "back_home": "Back to home",
        "rate_title": "Too many attempts",
        "rate_message": "An incorrect code was entered several times. Please try again a little later.",
        "rate_retry": "For security, verification from this address is temporarily limited (10 minutes).",
        "missing_chars": "{n} characters needed",
        "bad_format_title": "Invalid code format",
        "bad_format_message": (
            "The certificate code must be in the format MB-XXXXX-XXXXX. "
            "You can find the code in the bottom-left corner of the certificate."
        ),
        "not_found_title": "Certificate not found",
        "not_found_message": (
            "No certificate with this number was found in the Meros Bilim database. "
            "Please check that you entered the code correctly and try again."
        ),
        "page404_title": "Page not found",
        "page404_message": (
            "The page you requested does not exist. "
            "Return to the home page to verify a certificate."
        ),
        # Subjects, reason and date
        "unknown_name": "Unknown",
        "unknown_subject": "Unknown subject",
        "subject_ingliz": "English language",
        "subject_dinshunoslik": "Religious studies",
        "subject_random": "Mixed test",
        "reason_random": (
            "Awarded for completing the mixed test in English language and "
            "religious studies with a score of {percent}%."
        ),
        "reason_subject": "Awarded for completing the {subject} test with a score of {percent}%.",
    },
}

MONTHS = {
    "uz": (
        "yanvar", "fevral", "mart", "aprel", "may", "iyun",
        "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr",
    ),
    "ru": (
        "января", "февраля", "марта", "апреля", "мая", "июня",
        "июля", "августа", "сентября", "октября", "ноября", "декабря",
    ),
    "en": (
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ),
}


def normalize_lang(raw: object) -> str:
    """Faqat uz/ru/en tillarini qabul qiladi, qolganlarida o'zbekchani qaytaradi."""
    code = str(raw or "").strip().lower()
    return code if code in LANGS else DEFAULT_LANG


def text(lang: str, key: str) -> str:
    lang = normalize_lang(lang)
    return TEXT[lang][key]


def missing_text(lang: str, n: int) -> str:
    lang = normalize_lang(lang)
    if lang == "en":
        return f"{n} character{'s' if n != 1 else ''} needed"
    return text(lang, "missing_chars").format(n=n)
