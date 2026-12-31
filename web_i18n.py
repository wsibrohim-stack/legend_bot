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
        "subject_ingliz": "Ingliz tili (60-70)",
        "subject_ingliz_48soat": "Ingliz tili (48 soat)",
        "subject_dinshunoslik": "Dinshunoslik",
        "subject_religiovedenie": "Dinshunoslik (ruscha)",
        "subject_amaliy_matematika": "Amaliy matematika 1",
        "subject_falsafa": "Falsafa",
        "subject_filosofiya": "Falsafa (ruscha)",
        "subject_iakt": "IAKTT-2026",
        "subject_iqtisodiyot": "Iqtisodiy nazariya",
        "subject_ekonomicheskaya": "Iqtisodiy nazariya (ruscha)",
        "subject_random": "Aralash test",
        "reason_random": (
            "Barcha fanlar boʻyicha aralash testni "
            "{percent}% natija bilan yakunlaganligi uchun berilgan."
        ),
        "reason_subject": "{subject} fanidan testni {percent}% natija bilan yakunlaganligi uchun berilgan.",
        # SEO, navigatsiya, rasmiy belgi
        "seo_description": (
            "Meros Bilim — Ingliz tili, Dinshunoslik, Falsafa va Iqtisodiy nazariya "
            "fanlaridan (oʻzbek va rus tillarida) onlayn testlar, 85% va undan yuqori "
            "natijaga rasmiy sertifikat hamda sertifikatlarni tekshirish xizmati."
        ),
        "verified_title": "Rasmiy sayt",
        "nav_home": "Bosh sahifa",
        "nav_about": "Biz haqimizda",
        "dock_verify": "Tekshirish",
        "dock_about": "Haqida",
        "theme_day": "Kunduzgi",
        "theme_night": "Tungi",
        "theme_to_light": "Kunduzgi rejimga oʻtish",
        "theme_to_dark": "Tungi rejimga oʻtish",
        "chip_title": "Rasmiy baza",
        "chip_text": "Sertifikat tasdiqlangan",
        "preview_alt": "Meros Bilim rasmiy sertifikati",
        "footer_nav_aria": "Sayt boʻlimlari",
        # Qo'llab-quvvatlash bloki
        "support_aria": "Qoʻllab-quvvatlash va aloqa",
        "support_title": "Qoʻllab-quvvatlash",
        "support_text": (
            "Savolingiz yoki taklifingiz bormi? Telegram tugmasini bosing — avval rasmiy bot ochiladi, "
            "soʻng shu yerda ishlab chiqaruvchi bilan bevosita bogʻlanish havolasi paydo boʻladi."
        ),
        "support_btn": "Telegram",
        "support_hint": (
            "Tugmani bosing: avval bot ochiladi, soʻng ishlab chiqaruvchi bilan bogʻlanish "
            "havolasi shu yerda koʻrinadi."
        ),
        "dev_label": "Ishlab chiqaruvchi bilan bogʻlanish",
        # "Biz haqimizda" sahifasi
        "about_logo_aria": "Meros Bilim haqida maʼlumot",
        "about_title": "Biz haqimizda — Meros Bilim",
        "about_meta_description": (
            "Meros Bilim haqida toʻliq maʼlumot: platforma, testlar, rasmiy sertifikatlar, "
            "ularni tekshirish tartibi va rasmiy aloqa manzillari."
        ),
        "about_eyebrow": "BIZ HAQIMIZDA",
        "about_h1": "Meros Bilim — <em>bilim sari ishonchli qadam</em>",
        "about_lead": (
            "Meros Bilim — oʻzbek tilidagi zamonaviy onlayn taʼlim platformasi. Uning Telegram boti va "
            "rasmiy tekshiruv sayti orqali foydalanuvchilar bilimlarini sinab koʻradi, xatolar ustida "
            "ishlaydi va yutuqlarini rasmiy sertifikat bilan tasdiqlaydi."
        ),
        "about_facts_aria": "Asosiy koʻrsatkichlar",
        "about_fact1_title": "8 ta fan",
        "about_fact1_text": "1334 savol: ingliz tili, dinshunoslik, falsafa va iqtisodiy nazariya (oʻzbek va rus tillarida)",
        "about_fact2_title": "🔍 Kalit so'z",
        "about_fact2_text": "Kalit so'z bo'yicha fan, savol, to'g'ri javob va izoh ko'rsatiladi",
        "about_fact3_title": "85%+",
        "about_fact3_text": "Sertifikat uchun minimal natija",
        "about_fact4_title": "24/7",
        "about_fact4_text": "Bot va tekshiruv sayti kecha-yu kunduz ishlaydi",
        "about_who_title": "Biz kimmiz?",
        "about_who_p1": (
            "Meros Bilim — bilimni qadrlaydigan va oʻrganishni odatga aylantirishni maqsad qilgan "
            "jamoa loyihasi. Shiorimiz: «Test • Oʻrgan • Yut»."
        ),
        "about_who_p2": (
            "Platforma oddiy gʻoyaga asoslanadi: har bir test — bu bilimni mustahkamlash, xatolarni aniqlash "
            "va oʻz natijangizni obyektiv baholash imkonidir. Shu sababli botda test natijasidan tashqari "
            "har bir xato uchun izoh va kalit soʻzlar ham beriladi."
        ),
        "about_what_title": "Nimalarni taklif qilamiz?",
        "about_offer_1": (
            "Barcha fanlardan 1334 ta test — har bir javobdan soʻng izoh va kalit soʻzlar bilan."
        ),
        "about_offer_2": (
            "📕 Xatolarim — xato qilingan savollarni qayta ishlash; toʻgʻri javob bersangiz, "
            "savol roʻyxatdan oʻchadi."
        ),
        "about_offer_3": (
            "🎲 Random test — barcha fanlardan 30 ta yangi savol; oldingi urinishlardagi savollar "
            "takrorlanmaydi."
        ),
        "about_offer_4": (
            "🔍 Kalit so'z — kalit so'zni yozsangiz, u qaysi fandagi qaysi savolga tegishli ekani, "
            "to'g'ri javob va izoh ko'rsatiladi."
        ),
        "about_offer_5": (
            "🎓 Sertifikat — testni 85% va undan yuqori natija bilan yakunlasangiz, rasmiy sertifikat "
            "beriladi."
        ),
        "about_cert_title": "Sertifikat qanday beriladi?",
        "about_cert_p1": (
            "Oddiy yoki random testni 85% va undan yuqori natija bilan yakunlasangiz, sizga "
            "Meros Bilimning rasmiy sertifikati beriladi. Xatolar ustida ishlash rejimida sertifikat "
            "berilmaydi."
        ),
        "about_cert_p2": (
            "Har bir sertifikatda ism-familiya (bosh harflar katta), fan, natija, sana, unikal sertifikat "
            "raqami (MB-XXXXX-XXXXX) va QR kod boʻladi. Sertifikat rasmiy muhr bilan tasdiqlanadi."
        ),
        "about_verify_title": "Sertifikatni istalgan joyda tekshiring",
        "about_verify_p1": (
            "Sertifikatdagi QR kodni skanerlang yoki saytda sertifikat raqamini kiriting — haqiqiyligi bir "
            "necha soniyada tasdiqlanadi. Kimga, qaysi fan va natija uchun, qachon berilgani kabi toʻliq "
            "maʼlumotlar faqat toʻgʻri kod yoki QR orqali ochiladi."
        ),
        "about_security_title": "Xavfsizlik va maxfiylik",
        "about_security_p1": (
            "Sayt sertifikat kodlarini jurnalga yozmaydi, maʼlumotlarni faqat rasmiy bazadan oʻqiydi va "
            "barcha sahifalarni himoyalangan ulanish orqali taqdim etadi. Notoʻgʻri urinishlar koʻp boʻlsa, "
            "tekshiruv vaqtincha cheklanadi."
        ),
        "about_contacts_title": "Rasmiy maʼlumotlar",
        "about_c_org": "Tashkilot",
        "about_c_org_v": "Meros Bilim",
        "about_c_type": "Faoliyat",
        "about_c_type_v": "Onlayn taʼlim va bilimni baholash",
        "about_c_bot": "Telegram bot",
        "about_c_site": "Rasmiy sayt",
        "about_c_dev": "Ishlab chiqaruvchi",
        "about_c_lang": "Xizmat tili",
        "about_c_lang_v": "Oʻzbek, rus, ingliz",
        "about_cta_verify": "Sertifikatni tekshirish",
        "about_cta_bot": "Telegram botni ochish",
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
        "subject_ingliz": "Английский язык (60-70)",
        "subject_ingliz_48soat": "Английский язык (48 часов)",
        "subject_dinshunoslik": "Религиоведение (узб.)",
        "subject_religiovedenie": "Религиоведение (рус.)",
        "subject_amaliy_matematika": "Прикладная математика 1",
        "subject_falsafa": "Философия (узб.)",
        "subject_filosofiya": "Философия (рус.)",
        "subject_iakt": "ИАКТТ-2026",
        "subject_iqtisodiyot": "Экономическая теория (узб.)",
        "subject_ekonomicheskaya": "Экономическая теория (рус.)",
        "subject_random": "Смешанный тест",
        "reason_random": (
            "Выдан за прохождение смешанного теста по всем предметам "
            "с результатом {percent}%."
        ),
        "reason_subject": "Выдан за прохождение теста по предмету «{subject}» с результатом {percent}%.",
        # SEO, навигация, официальный знак
        "seo_description": (
            "Meros Bilim — онлайн-тесты по религиоведению, философии, экономической теории "
            "(на узбекском и русском языках) и английскому языку, официальные сертификаты "
            "при результате от 85% и сервис проверки сертификатов."
        ),
        "verified_title": "Официальный сайт",
        "nav_home": "Главная",
        "nav_about": "О нас",
        "dock_verify": "Проверка",
        "dock_about": "О нас",
        "theme_day": "Дневной",
        "theme_night": "Ночной",
        "theme_to_light": "Перейти на дневной режим",
        "theme_to_dark": "Перейти на ночной режим",
        "chip_title": "Официальная база",
        "chip_text": "Сертификат подтверждён",
        "preview_alt": "Официальный сертификат Meros Bilim",
        "footer_nav_aria": "Разделы сайта",
        # Блок поддержки
        "support_aria": "Поддержка и связь",
        "support_title": "Поддержка",
        "support_text": (
            "Есть вопрос или предложение? Нажмите кнопку Telegram — сначала откроется официальный бот, "
            "затем здесь появится ссылка для прямой связи с разработчиком."
        ),
        "support_btn": "Telegram",
        "support_hint": (
            "Нажмите кнопку: сначала откроется бот, затем здесь появится ссылка для связи с разработчиком."
        ),
        "dev_label": "Связь с разработчиком",
        # Страница "О нас"
        "about_logo_aria": "О Meros Bilim",
        "about_title": "О нас — Meros Bilim",
        "about_meta_description": (
            "Подробная информация о Meros Bilim: платформа, тесты, официальные сертификаты, "
            "порядок их проверки и официальные контакты."
        ),
        "about_eyebrow": "О НАС",
        "about_h1": "Meros Bilim — <em>надёжный шаг к знаниям</em>",
        "about_lead": (
            "Meros Bilim — современная образовательная онлайн-платформа на узбекском языке. Через "
            "Telegram-бота и официальный сайт проверки пользователи проверяют свои знания, работают "
            "над ошибками и подтверждают достижения официальным сертификатом."
        ),
        "about_facts_aria": "Основные показатели",
        "about_fact1_title": "8 предметов",
        "about_fact1_text": "1334 вопроса: религиоведение, философия, экономическая теория (на узбекском и русском) и английский язык",
        "about_fact2_title": "🔍 Ключевое слово",
        "about_fact2_text": "По ключевому слову показываются предмет, вопрос, правильный ответ и пояснение",
        "about_fact3_title": "85%+",
        "about_fact3_text": "Минимальный результат для сертификата",
        "about_fact4_title": "24/7",
        "about_fact4_text": "Бот и сайт проверки работают круглосуточно",
        "about_who_title": "Кто мы?",
        "about_who_p1": (
            "Meros Bilim — командный проект, который ценит знания и ставит целью сделать обучение "
            "привычкой. Наш девиз: «Тест • Учись • Побеждай»."
        ),
        "about_who_p2": (
            "Платформа основана на простой идее: каждый тест — это возможность закрепить знания, "
            "выявить ошибки и объективно оценить свой результат. Поэтому бот показывает не только "
            "результат, но и пояснение с ключевыми словами к каждому неверному ответу."
        ),
        "about_what_title": "Что мы предлагаем?",
        "about_offer_1": (
            "Тесты по всем предметам — 1334 вопроса с пояснением и ключевыми словами после каждого ответа."
        ),
        "about_offer_2": (
            "📕 Мои ошибки — повторная работа над неверными вопросами; после правильного ответа "
            "вопрос исчезает из списка."
        ),
        "about_offer_3": (
            "🎲 Random-тест — 30 новых вопросов из всех предметов; вопросы прошлых попыток "
            "не повторяются."
        ),
        "about_offer_4": (
            "🔍 Ключевое слово — введите слово: бот покажет, к какому предмету и вопросу оно "
            "относится, правильный ответ и пояснение."
        ),
        "about_offer_5": (
            "🎓 Сертификат — при результате 85% и выше по тесту выдаётся официальный сертификат."
        ),
        "about_cert_title": "Как выдаётся сертификат?",
        "about_cert_p1": (
            "Если вы завершили обычный или random-тест с результатом 85% и выше, вам "
            "выдаётся официальный сертификат Meros Bilim. В режиме работы над ошибками сертификат "
            "не выдаётся."
        ),
        "about_cert_p2": (
            "В каждом сертификате указаны имя и фамилия (с заглавных букв), предмет, результат, дата, "
            "уникальный номер (MB-XXXXX-XXXXX) и QR-код. Сертификат заверен официальной печатью."
        ),
        "about_verify_title": "Проверьте сертификат где угодно",
        "about_verify_p1": (
            "Отсканируйте QR-код на сертификате или введите его номер на сайте — подлинность "
            "подтверждается за несколько секунд. Полные данные (кому, за какой предмет и результат, "
            "когда выдан) открываются только по правильному коду или QR."
        ),
        "about_security_title": "Безопасность и конфиденциальность",
        "about_security_p1": (
            "Сайт не записывает коды сертификатов в журналы, читает данные только из официальной базы "
            "и предоставляет все страницы по защищённому соединению. При большом числе неверных "
            "попыток проверка временно ограничивается."
        ),
        "about_contacts_title": "Официальная информация",
        "about_c_org": "Организация",
        "about_c_org_v": "Meros Bilim",
        "about_c_type": "Деятельность",
        "about_c_type_v": "Онлайн-обучение и оценка знаний",
        "about_c_bot": "Telegram-бот",
        "about_c_site": "Официальный сайт",
        "about_c_dev": "Разработчик",
        "about_c_lang": "Языки сервиса",
        "about_c_lang_v": "Узбекский, русский, английский",
        "about_cta_verify": "Проверить сертификат",
        "about_cta_bot": "Открыть Telegram-бота",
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
        "subject_ingliz": "English (60-70)",
        "subject_ingliz_48soat": "English (48 hours)",
        "subject_dinshunoslik": "Religious studies (Uzbek)",
        "subject_religiovedenie": "Religious studies (Russian)",
        "subject_amaliy_matematika": "Applied mathematics 1",
        "subject_falsafa": "Philosophy (Uzbek)",
        "subject_filosofiya": "Philosophy (Russian)",
        "subject_iakt": "IAKTT-2026",
        "subject_iqtisodiyot": "Economic theory (Uzbek)",
        "subject_ekonomicheskaya": "Economic theory (Russian)",
        "subject_random": "Mixed test",
        "reason_random": (
            "Awarded for completing the mixed test across all subjects "
            "with a score of {percent}%."
        ),
        "reason_subject": "Awarded for completing the {subject} test with a score of {percent}%.",
        # SEO, navigation, official badge
        "seo_description": (
            "Meros Bilim — online tests in religious studies, philosophy and economic theory "
            "(in Uzbek and Russian) and English, official certificates for scores of 85% or "
            "higher, and a certificate verification service."
        ),
        "verified_title": "Official website",
        "nav_home": "Home",
        "nav_about": "About us",
        "dock_verify": "Verify",
        "dock_about": "About",
        "theme_day": "Light",
        "theme_night": "Dark",
        "theme_to_light": "Switch to light mode",
        "theme_to_dark": "Switch to dark mode",
        "chip_title": "Official registry",
        "chip_text": "Certificate verified",
        "preview_alt": "Official Meros Bilim certificate",
        "footer_nav_aria": "Site sections",
        # Support block
        "support_aria": "Support and contact",
        "support_title": "Support",
        "support_text": (
            "Have a question or suggestion? Press the Telegram button — the official bot opens first, "
            "then a direct link to the developer appears right here."
        ),
        "support_btn": "Telegram",
        "support_hint": (
            "Press the button: the bot opens first, then a link to contact the developer appears here."
        ),
        "dev_label": "Contact the developer",
        # About page
        "about_logo_aria": "About Meros Bilim",
        "about_title": "About us — Meros Bilim",
        "about_meta_description": (
            "Full information about Meros Bilim: the platform, tests, official certificates, "
            "how to verify them and official contacts."
        ),
        "about_eyebrow": "ABOUT US",
        "about_h1": "Meros Bilim — <em>a reliable step towards knowledge</em>",
        "about_lead": (
            "Meros Bilim is a modern online learning platform in the Uzbek language. Through its "
            "Telegram bot and official verification website, users test their knowledge, learn from "
            "mistakes and confirm their achievements with an official certificate."
        ),
        "about_facts_aria": "Key facts",
        "about_fact1_title": "8 subjects",
        "about_fact1_text": "1,334 questions: religious studies, philosophy, economic theory (in Uzbek and Russian) and English",
        "about_fact2_title": "🔍 Keyword",
        "about_fact2_text": "Keyword search shows the subject, question, correct answer and explanation",
        "about_fact3_title": "85%+",
        "about_fact3_text": "Minimum score required for a certificate",
        "about_fact4_title": "24/7",
        "about_fact4_text": "The bot and verification site are always available",
        "about_who_title": "Who we are",
        "about_who_p1": (
            "Meros Bilim is a team project that values knowledge and aims to make learning a habit. "
            "Our motto: “Test • Learn • Win”."
        ),
        "about_who_p2": (
            "The platform is built on a simple idea: every test is a chance to strengthen knowledge, "
            "find mistakes and assess your result objectively. That is why the bot explains every wrong "
            "answer and highlights key words."
        ),
        "about_what_title": "What we offer",
        "about_offer_1": (
            "Tests in every subject — 1,334 questions with an explanation and key words after every answer."
        ),
        "about_offer_2": (
            "📕 My mistakes — revisit questions you got wrong; answer correctly and the question "
            "is removed from the list."
        ),
        "about_offer_3": (
            "🎲 Random test — 30 fresh questions from all subjects; questions from earlier attempts "
            "are never repeated."
        ),
        "about_offer_4": (
            "🔍 Keyword — type a keyword and the bot shows which subject and question it belongs to, "
            "the correct answer and the explanation."
        ),
        "about_offer_5": (
            "🎓 Certificate — complete a test with 85% or higher and receive an official certificate."
        ),
        "about_cert_title": "How certificates are awarded",
        "about_cert_p1": (
            "If you complete a regular or random test with a score of 85% or higher, you receive "
            "an official Meros Bilim certificate. No certificate is awarded in mistakes-practice mode."
        ),
        "about_cert_p2": (
            "Every certificate shows the holder’s full name (capitalised), subject, score, date, a "
            "unique certificate number (MB-XXXXX-XXXXX) and a QR code. The certificate is authenticated "
            "with an official seal."
        ),
        "about_verify_title": "Verify a certificate anywhere",
        "about_verify_p1": (
            "Scan the QR code on the certificate or enter its number on this website — authenticity "
            "is confirmed within seconds. Full details (who, which subject and score, when issued) are "
            "shown only after a correct code or QR scan."
        ),
        "about_security_title": "Security and privacy",
        "about_security_p1": (
            "The website does not log certificate codes, reads data only from the official database "
            "and serves every page over a secure connection. Too many incorrect attempts temporarily "
            "limit verification."
        ),
        "about_contacts_title": "Official information",
        "about_c_org": "Organisation",
        "about_c_org_v": "Meros Bilim",
        "about_c_type": "Activity",
        "about_c_type_v": "Online learning and knowledge assessment",
        "about_c_bot": "Telegram bot",
        "about_c_site": "Official website",
        "about_c_dev": "Developer",
        "about_c_lang": "Service languages",
        "about_c_lang_v": "Uzbek, Russian, English",
        "about_cta_verify": "Verify a certificate",
        "about_cta_bot": "Open the Telegram bot",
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
