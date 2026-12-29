# Meros Bilim — test yechish boti

Telegram bot: [@legend_917_bot](https://t.me/legend_917_bot)

## Bot qanday ishlaydi

1. **`/start`** — har safar parol so'raydi (avval kirgan bo'lsangiz ham).
2. Parol: Render'dagi `PASSWORD` (yoki `.env` dagi `PASSWORD`) (katta-kichik harf farqlanadi).
3. Parol to'g'ri bo'lsa, **ism va familyani to'liq kiritish majburiy** (kamida 2 so'z, masalan: `Aziz Karimov`). Kiritilgach bosh menyu chiqadi: fanlar, `📊 Natijalarim`, `🏆 Reyting`, `📕 Xatolarim`, `📅 Kunlik test`, `🎲 Random`, `🚪 Chiqish`.
4. Fan tanlanadi va savollar ketma-ket chiqadi: sarlavhada fan ikonkasi, jarayon chizig'i (`▰▰▱▱...`) va savol raqami; variantlar to'liq matnda ko'rinadi, javob esa `A`, `B`, `C`, `D` tugmalari orqali tanlanadi. Yangi fanlarda hamda random/kunlik testlarda har bir savol ustida uning darajasi — `📘 Standart` yoki `🔥 Murakkab` — ko'rsatiladi.
5. Javob **to'g'ri** bo'lsa: variant `✅` bilan belgilanadi, `✅ To'g'ri javob!` va "Keyingi savol" tugmasi chiqadi.
6. Javob **xato** bo'lsa:
   - xato variant `❌` va chizilgan holda, to'g'ri variant `✅` va qalin holda belgilanadi;
   - sizning javobingiz va to'g'ri javob alohida ko'rsatiladi;
   - **💡 Nega xato?** — izoh chiqadi, unda `kalit_sozlar` avtomatik **qalin** qilib ajratiladi;
   - **🔑 Kalit so'zlar** alohida ro'yxat bo'lib chiqadi.
7. `📕 Xatolarim` — xato qilingan savollarni qayta ishlash. To'g'ri javob bersangiz, savol xatolar ro'yxatidan o'chadi.
8. `📊 Natijalarim` — nechta test yechilgani, o'rtacha foiz, fanlar bo'yicha statistika, XP ball, daraja, kunlik seriya va olingan sertifikatlar soni.
9. Test tugagach: jarayon chizig'i, to'g'ri/xato soni, foiz, baho, olingan XP (to'g'ri javoblar, yakunlash, kunlik va seriya bonuslari) hamda daraja chiqadi.
10. **🎲 Random** — har bosilganda mavjud barcha fanlardan **yangi 30 ta savol** istalgan joyidan aralashtirib olinadi; standart va murakkab savollar taxminan teng (15/15) taqsimlanadi, har bir savolda darajasi yoziladi. Oldingi random testda chiqqan savollar takrorlanmaydi. Har bir savol yonida o'z fanining ikonkasi va nomi ko'rsatiladi. Natija `Random test` sifatida saqlanadi.
11. **📅 Kunlik test** — fan tanlash ekrani chiqadi (fanlar, `🎲 Random` va `🏠 Bosh menyuga qaytish` tugmalari). Kuniga jami **20 ta savol** ishlash mumkin: qaysi fan yoki random tanlansa ham, shu kundagi javoblar hisoblanib, qolgan savollar soni ko'rsatiladi. Limit tugagach yangi kunlik test boshlanmaydi. Kunlik random ham barcha fanlardan savol oladi va standart/murakkab darajalarni aralashtiradi, lekin asosiy Random'dan farqli — kunlik qolgan limit (ko'pi bilan 20 ta) va oldingi random savollarini takrorlamaydi.
12. **🎓 Sertifikat:** har qanday oddiy test, random yoki kunlik test **85% va undan yuqori** natija bilan yakunlansa, sertifikat beriladi (kunlik randomda fan nomi `Aralash test` bo'ladi). Kiritgan to'liq ism-familiyangiz, fan nomi, foiz, to'g'ri javoblar soni, sana va noyob sertifikat raqami bilan PNG rasm yuboriladi. Sertifikatda QR kod ham bo'ladi: u `https://legend-917-bot.onrender.com/verify?code=...` manziliga olib boradi. 85% dan past natijada sertifikat berilmaydi; xatolar ustida ishlash rejimida ham sertifikat berilmaydi.
13. `🚪 Chiqish` yoki qayta `/start` — keyingi safar yana parol va ism-familiya so'raladi.
14. `/help` — qisqacha qo'llanma.
15. `/admin` — (yashirin, shaxsiy chatda) admin bildirishnomalari uchun chat ID ni eslab qoladi.

### Mukofot, daraja va haftalik reyting

- **⭐️ XP (ball):** har bir to'g'ri javob uchun **+2 XP**, testni yakunlash uchun **+5 XP** (xatolar ustida ishlash rejimidan tashqari). Kunlik testni yakunlash uchun qo'shimcha **+10 XP** va kunlik seriya bonusi: ketma-ket kunlar uchun `kun × 2 XP` (ko'pi bilan 7 kun = +14 XP). Bir kunda ikkinchi kunlik test yechilsa seriya takrorlanmaydi.
- **🏅 Daraja:** har **100 XP** da keyingi daraja. Unvonlar: 1–2-daraja `Boshlovchi`, 3–4 `Izlanuvchi`, 5–7 `Bilimdon`, 8–10 `Ustoz`, 11+ `Afsonaviy`. Test yakunida yangi darajaga chiqilsa `🎉 Yangi daraja!` deb yoziladi.
- **🏆 Reyting:** bosh menyudagi `🏆 Reyting` tugmasi joriy hafta (dushanbadan boshlab, O'zbekiston vaqti) TOP-10, o'tgan hafta g'oliblari va umumiy TOP-5 ni ism bilan ko'rsatadi; foydalanuvchi o'z haftalik va umumiy o'rnini ham ko'radi.
- **🎁 Haftalik bonuslar:** har dushanba ertalab (00:05, O'zbekiston vaqti) yakunlangan hafta uchun TOP-3 ga bonus XP beriladi: 🥇 1-o'rin **+100 XP**, 🥈 2-o'rin **+60 XP**, 🥉 3-o'rin **+40 XP**. Bonus g'oliblarga bot orqali xabar qilinadi, umumiy XPga qo'shiladi, lekin keyingi haftalik reytingga hisoblanmaydi. Har bir hafta faqat bir marta hisoblanadi (`weekly_bonus_settlements`), bot qayta ishga tushganda ham o'tkazib yuborilgan haftalar avtomatik yopiladi.
- Reytingda ism sifatida foydalanuvchining kiritgan to'liq ismi (yoki mavjud bo'lmasa Telegram ismi) ko'rsatiladi.

### Dizayn va profil

- Xabarlar Telegram HTML formatida: sarlavhalar, `blockquote` izohlar, monospace jarayon chizig'i va belgilangan variantlar.
- Har bir fan o'z ikonkasi bilan: 🇬🇧 Ingliz tili, 🕌 Dinshunoslik, 🧮 Amaliy matematika 1, 🦉 Falsafa, 💻 IAKTT-2026, 📈 Iqtisodiy nazariya.
- Bot profili: nomi `Meros Bilim`, tavsif, `/start` va `/help` buyruqlari hamda Meros Bilim logotipi (`assets/avatar.png`) — parol yoki eski brendga aloqador matnsiz.
- Sertifikat rasmi `certificate.py` tomonidan chiziladi: `assets/certificate_base.png` shabloni (1536×1024), ism-familiya va sana uchun `DejaVu Serif Bold` shrifti (ism va familyaning bosh harflari aniq katta harflar bo'lib ko'rinadi), `assets/signature.png` imzosi, imzo yonida ko'k rasmiy muhr (pechat: ikki halqa, «MEROS BILIM», «RASMIY SERTIFIKAT», yulduzchalar va «MB» monogrammasi), pastki chap burchakda QR kod va `MB-XXXXX-XXXXX` sertifikat raqami. Rasm yaratib bo'lmasa, xuddi shu ma'lumotlar bilan matnli sertifikat yuboriladi. Sertifikat matnida "xalqaro" yoki shunga o'xshash daraja so'zlari ishlatilmaydi.
- Sana sertifikatda asl serif uslubida (shrift, o'lcham va rang o'zgarmaydi); faqat har bir sertifikat raqami uchun joyi `±24` piksel o'ngga yoki chapga va `±2` piksel yuqori/pastga suriladi. Sana qiymatining o'zi (masalan `26.12.2026`) o'zgarmaydi va yozuv "SANA / DATE" chizig'i hamda bezaklar ichida qoladi; bir xil sertifikat har doim bir xil ko'rinadi. Muhr ham har sertifikatda bir oz boshqa burchakka ( `±8°` ) burilgan bo'ladi.
- Hurmat uchun ism-familiya har doim bosh harflar bilan saqlanadi va ko'rsatiladi: foydalanuvchi `abdug'aniyev muhammad` yoki `ABDUG'ANIYEV MUHAMMAD` deb kiritsa ham, bot, sertifikat va saytda `Abdug'aniyev Muhammad` ko'rinadi (chiziqchali qismlar ham: `abdul-aziz` → `Abdul-Aziz`). Bu `names.py` dagi `format_full_name()` orqali kiritishda, sertifikat yaratishda va saytda qo'llanadi.
- Sertifikat raqami taxmin qilib bo'lmaydigan tasodifiy kod (`MB-` + 10 belgi, chalkashtiruvchi `I/L/O/U/0/1` belgilarisiz) sifatida yaratiladi. Har bir sertifikatda ism-familiya, fan, natija, sana va kod bazada saqlanadi.
- Sertifikat dizaynini GPT orqali qatlamma-qatlam o'zgartirish uchun tayyor promptlar: [`SERTIFIKAT_GPT_PROMPT.md`](SERTIFIKAT_GPT_PROMPT.md).
- Tayyor sertifikatlar: [`sample_certificate.png`](sample_certificate.png) (`Aziz Karimov`, `MB-NAMUN-A0001`), [`sample_certificate_ibrohim.png`](sample_certificate_ibrohim.png) (`Abdug'aniyev Ibrohim`, `MB-SWVWD-S7M83`) va [`certificate_abduganiyev_muhammad.png`](certificate_abduganiyev_muhammad.png) (`Abdug'aniyev Muhammad`, `MB-3HXXS-YNR7M`, oddiy Ingliz tili testi — 120/136 = 88%). Ularning QR kodlari ishlaydigan tekshiruv sahifasiga olib boradi.

## Sertifikatni tekshirish sayti

Bot bilan bir jarayonda, Render bergan `PORT` da Meros Bilim logotipli tekshiruv sayti ham ishlaydi:

- `https://legend-917-bot.onrender.com/` — bosh sahifa: logotip, sertifikat kodini kiritish maydoni, sertifikat ko'rinishi, "Haqiqiylik / Sabab va sana / Tezkor QR" ma'lumot kartalari, yuqorida **"Biz haqimizda"** havolasi, kunduzgi/tungi rejim tugmasi va uch til tanlagichi.
- `https://legend-917-bot.onrender.com/about` — **"Biz haqimizda"** sahifasi: MB logotipi bosilganda ochiladi (`/haqimizda` va `/biz-haqimizda` ham shu sahifaga olib boradi). Rasmiy uslubda: platforma haqida ma'lumot, `6 fan`, `20 + 30`, `85%+`, `24/7` ko'rsatkichlari, imkoniyatlar roʻyxati, sertifikat berish qoidalari, tekshirish tartibi, xavfsizlik va rasmiy maʼlumotlar (`@legend_917_bot`, `@cs_legenda`, sayt manzili). Sahifa uch tilda ham ishlaydi (`/about?lang=ru`, `/about?lang=en`) va yuqorida "← Bosh sahifa" havolasi bor.
- **Qoʻllab-quvvatlash bloki** (barcha sahifalarda, pastda): `Telegram` tugmasi avval rasmiy botni (`https://t.me/legend_917_bot`) yangi oynada ochadi, shu zahoti saytda ishlab chiqaruvchi bilan bogʻlanish havolasi — `@cs_legenda` (`https://t.me/cs_legenda`) paydo boʻladi. Tanlov brauzerda (`localStorage`, `mb_support_clicked`) eslab qolinadi; JavaScript oʻchirilgan boʻlsa, `@cs_legenda` `<noscript>` orqali baribir koʻrsatiladi. Bot menyusidagi `/help` matnida ham sayt va ishlab chiqaruvchi koʻrsatilgan.
- Sayt tepasida `UZB`, `RUS`, `ING` til tanlagichi bor: `UZB` — yangi o'zbek (lotin) tili, `RUS` — ruscha, `ING` — inglizcha. Til `?lang=uz`, `?lang=ru`, `?lang=en` orqali tanlanadi (standart — o'zbekcha); tanlangan til bosh sahifa, "Biz haqimizda", natija, xato sahifalari va forma yuborishda saqlanadi, natija sahifasida sertifikat kodi ham til almashtirganda yo'qolmaydi.
- `https://legend-917-bot.onrender.com/verify?code=MB-NAMUN-A0001` — sertifikat tekshiruv natijasini ko'rish (QR ham shu manzilga olib boradi); ruscha va inglizcha uchun `&lang=ru` yoki `&lang=en` qo'shiladi.
- To'liq ma'lumotlar — egasining ismi, fan, foiz, to'g'ri javoblar soni, nima uchun va qachon berilgani (O'zbekiston vaqti), holati — **faqat to'g'ri sertifikat kodi kiritilganda yoki QR kod skanerlanganda** ochiladi. Boshqa hollarda umumiy "topilmadi" javobi qaytadi. Saytda barcha haqiqiy yozuvlar kabi namunaviy yozuvlar ham "Rasmiy sertifikat" va "Meros Bilim boti (@legend_917_bot) orqali berilgan rasmiy sertifikat" deb ko'rsatiladi; "Namuna" belgisi ishlatilmaydi.
- Kod kichik/katta harfda, bo'sh joylar yoki chiziqchalarsiz ham kiritilishi mumkin (`mbnamuna0001` kabi). Yangi `MB-...` kodlarida maydon `MB-` prefiksini va chiziqchalarini avtomatik qo'yadi; kod to'liq bo'lmasa, "Tekshirish" bosilganda maydon qizil bo'lib, nechta harf yetishmayotganini yozadi (masalan, "1 ta harf kerak", ruscha "Не хватает символов: 1", inglizcha "1 character needed"). Kod formati tekshiriladi, bir IP dan ko'p noto'g'ri urinishlar 10 daqiqaga cheklanadi (brute-force himoyasi).
- Sayt sahifalari HTML-ekranlash (XSS himoyasi), `no-store` keshlash taqiqi, `Content-Security-Policy`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` sarlavhalari bilan chiqariladi; sertifikat kodlari server logiga yozilmaydi. Tashqi skript ishlatilmaydi: til xatolari, kod formati va qo'llab-quvvatlash tugmasi `/static/verify.js` orqali boshqariladi.
- **Dizayn — iOS 27 "Liquid Glass" uslubi:** sayt uslublari alohida `assets/site.css` faylida saqlanadi va har bir sahifaga inline joylanadi (tashqi CDN, shrift yoki skript yuklanmaydi). Ko'rinish: to'q ko'k/osmon fonida suzuvchi shisha yuqori panel, segmentlangan `UZB | RUS | ING` tanlagichi, gradient sarlavha, shisha tekshiruv kartasi, sertifikat ko'rinishi va suzuvchi "Rasmiy baza" chipi, shisha ma'lumot kartalari hamda "Biz haqimizda" bo'limlari. Bosh sahifadagi sertifikat ko'rinishi maxfiylik uchun bo'sh shablondan tayyorlangan `assets/certificate_preview.jpg` (`/static/certificate-preview.jpg`) — unda haqiqiy ism yoki QR yo'q.
- **Telefon/planshet uchun alohida joylashuv (≤880px):** yuqori panelda faqat logotip + nom + til tanlagichi qoladi, havolalar pastdagi suzuvchi 4 bo'limli dokka o'tadi: **Bosh sahifa · Tekshirish · Haqida · Kunduzgi/Tungi**. Hero bir ustunga tushadi, kod maydoni va "Tekshirish" tugmasi alohida qatorlarda (qulay bosish maydoni), ma'lumot kartalari iOS "inset grouped" ro'yxati ko'rinishida, "Biz haqimizda" ko'rsatkichlari 2 ustunda, tugmalar to'liq kenglikda. Katta ekranda (desktop) hero ikki ustunli, dok yashirin, yuqori panelda "Biz haqimizda" havolasi ko'rinadi.
- **Kunduzgi va tungi rejim:** yuqori paneldagi (telefonda dokdagi) tugma orqali almashtiriladi; tanlov `localStorage["mb_theme"]` da saqlanadi va keyingi tashriflarda eslab qolinadi. Sahifa chizilishidan oldin `<head>` dagi kichik inline skript mavzuni o'rnatadi (miltillash/FOUC yo'q), CSP'da uning SHA-256 xeshi ruxsat etilgan; `meta name="theme-color"` ham rejimga mos yangilanadi. Tungi rejim — to'q ko'k fon + oltin urg'u; kunduzgi rejim — yorug' osmon gradienti, oq shisha kartalar va to'q ko'k matn (kontrast saqlangan).
- **Tezlik nazorati ("siliq qotmasligi"):** `backdrop-filter` faqat kichik suzuvchi qatlamlarda — yuqori panel va mobil dokda; katta kartalarda blur yo'q (shisha ko'rinish statik gradient va yorug' chiziqlar bilan beriladi). Animatsiyalar faqat `transform`/`opacity` ustida, scroll paytida JS ishlamaydi (scroll listener yo'q), fon gradientlari statik (bitta yumshoq nurlanish faqat desktopda sekin `transform` bilan suzadi). `prefers-reduced-motion: reduce` animatsiyalarni o'chiradi; `prefers-reduced-transparency: reduce` va `backdrop-filter` qo'llamaydigan brauzerlar uchun ikkala rejimda ham tekis fon zaxirasi bor. 390px va 1440px o'lchamlarda tungi/kunduzgi rejimda scroll FPS o'lchovi: o'rtacha 16.67 ms (60 fps), p95 16.7–16.8 ms, 25 ms dan sekin kadr yo'q.
- **SEO / Google uchun:** bosh sahifa va "Biz haqimizda" `meta robots: index, follow, max-image-preview:large` bilan ochiladi (`X-Robots-Tag: noindex` yuborilmaydi) va `Cache-Control: public, max-age=0, must-revalidate` bilan keshlanadi; natija, xato va 404 sahifalari `noindex, nofollow, noarchive` bo'lib qoladi (maxfiy ma'lumot qidiruvga tushmaydi). Bosh sahifa va `/about` da `canonical`, `hreflang` (uz/ru/en + x-default), Open Graph/Twitter teglari va JSON-LD (`EducationalOrganization`, `WebSite`, `WebPage`/`AboutPage`; `sameAs`: bot va ishlab chiqaruvchi) bor. `/robots.txt` indekslashga ruxsat beradi, `/verify`, `/tekshirish`, `/sertifikat`, `/healthz` ni yopadi va `Sitemap` ni ko'rsatadi; `/sitemap.xml` ikkala sahifaning uch til variantini `hreflang` bilan beradi. Google Search Console tasdiqlash kodi `GOOGLE_SITE_VERIFICATION` env orqali qo'shiladi (meta teg bo'lib chiqadi). Bing/Yandex/Seznam/Naver uchun **IndexNow**: `/<kalit>.txt` fayli (kalit `INDEXNOW_KEY` env yoki standart `merosbilim917legendbot2026key`) ochiq beriladi va yangi sahifalar `api.indexnow.org` ga xabar qilinadi. Brend nomi yonida oltin "Rasmiy sayt ✓" belgisi turadi.
- **Muhim (Google "galochka"si):** Google'da "Meros Bilim" deb yozganda sayt chiqishi uchun uni Search Console'ga qo'shib, `sitemap.xml` ni yuborish va indekslashni so'rash kerak (sayt tomoni tayyor). **Galochka** (masalan, Google qidiruvidagi yoki xaritadagi tasdiqlangan belgi) sayt kodi bilan qo'yilmaydi — uni faqat hisob egasi Google Business Profile / Search Console egalik tasdiqlashidan o'tib oladi. Telegram'dagi ko'k galochka ham Fragment orqali rasmiy username sotib olishni talab qiladi.
- Saytda tekshirish uchun `MB-NAMUN-A0001`, `MB-SWVWD-S7M83` va `MB-3HXXS-YNR7M` (Abdug'aniyev Muhammad — oddiy Ingliz tili testi, 120/136 = 88%, `is_demo=0`) yozuvlari avtomatik qo'shiladi. Sertifikat namunalari ham aynan shu kodlar bilan `sample_certificate.png`, `sample_certificate_ibrohim.png` va `certificate_abduganiyev_muhammad.png` fayllarida.
- `/healthz` — bot va sayt ishlayotganini tekshiruvchi oddiy javob (`Meros Bilim boti ishlayapti`).
- Sayt manzili `PUBLIC_BASE_URL` (yoki Render'ning `RENDER_EXTERNAL_URL`) orqali o'zgartiriladi; standart qiymat — `https://legend-917-bot.onrender.com`.

> ⚠️ **Muhim (Render free plan):** bepul planda disk vaqtinchalik. Har deploy yoki restartda foydalanuvchilar, natijalar, sertifikatlar va tekshiruv bazasi tozalanadi — shuning uchun eski sertifikatlar yangi deploydan keyin saytda topilmasligi mumkin. Doimiy saqlash kerak bo'lsa, Render'ning pullik persistent diskini yoki tashqi ma'lumotlar bazasini ulash kerak.

## 1-usul: Render'ga joylash (kompyuter o'chiq bo'lsa ham ishlaydi)

Kerak: GitHub akkaunti (kodni repoga qo'yish uchun) va [Render](https://render.com) akkaunti (ikkalasi ham bepul).

### Qo'lda (Dashboard orqali, 5 daqiqa)

1. GitHub'da yangi repozitoriy yarating (masalan `legend_bot`). `C:\Users\aibro\legend_bot` ichidagi quyidagi fayllarni yuklang:
   `main.py`, `config.py`, `tests.json`, `requirements.txt`, `render.yaml`, `.gitignore`, `deploy_render.py`.
   (`data/`, `__pycache__/` va `.env` kerak emas — ularni yuklamang.)
2. Render Dashboard → **New → Blueprint** → GitHub repo'ni ulang. `render.yaml` o'zi o'qiladi.
   Yoki **New → Web Service** qilib qo'lda:
   - Runtime: `Python`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python main.py`
   - Plan: `Free`
   - Health Check Path: `/`
   - Region: `Frankfurt`
3. **Environment Variables** bo'limida:
   - `BOT_TOKEN` = bot tokeni
   - `PASSWORD` = siz tanlagan kuchli parol
   - `SHUFFLE_QUESTIONS` = `0` (ixtiyoriy, `1` qilsangiz savollar aralashadi)
4. **Deploy** ni bosing. Tayyor bo'lgach, sayt manzili beriladi: `https://legend-917-bot.onrender.com`.
5. **Muhim (free plan):** Render bepul xizmat 15 daqiqa harakatsizlikdan keyin uxlab qoladi. Bot va sayt doim javob berishi uchun:
   - Repodagi `.github/workflows/keepalive.yml` GitHub Actions orqali `https://legend-917-bot.onrender.com/healthz` manzilini uyg'oq tutadi: ish har 15 daqiqada navbatga qo'yiladi va bitta ish ~5 soat 45 daqiqa davomida har 4 daqiqada ping yuboradi (GitHub cron ba'zan 40–50 daqiqagacha kechikadi, shuning uchun uzluksiz tsikl ishlatiladi; bir vaqtda faqat bitta ish ketadi). Repoda **Actions** yoqilgan bo'lsin. 60 kun repo'da o'zgarish bo'lmasa, GitHub rejalashtirilgan workflow'larni o'chirib qo'yadi — o'shanda Actions bo'limidan qayta yoqing.
   - Render bepul planda oyiga **750 soat** beradi: bitta xizmat 24/7 ishlasa ham (oyiga ~720–744 soat) bu limitga sig'adi, lekin boshqa bepul xizmatlar bilan bo'lishmang.
   - Qo'shimcha kafolat uchun [UptimeRobot](https://uptimerobot.com) yoki [cron-job.org](https://cron-job.org) da shu `/healthz` manzilini har 5 daqiqada tekshirib turishga qo'yish mumkin (GitHub Actions kechikkan paytlarda ham uyg'oq tutadi).
   - Yoki Render'da pullik plan oling (u holda uyqu umuman bo'lmaydi).
6. Eslatma: bepul planda disk vaqtinchalik — har deploy/restartda statistika, "xatolar" va sertifikatlarni tekshirish bazasi tozalanadi. Savollar `tests.json` dan har doim qayta yuklanadi.

### Render API orqali avtomatik (API key bilan)

1. Render API key oling: Render Dashboard → Account Settings → **API Keys**.
2. Kod GitHub repoga yuklangan bo'lsin.
3. Kompyuterda:

```powershell
cd C:\Users\aibro\legend_bot
python deploy_render.py --key rnd_XXXXXXXX --repo https://github.com/USERNAME/legend_bot
```

Skript Render'da Web Service yaratadi, `BOT_TOKEN` va `PASSWORD` ni o'zi kiritadi va sayt manzilini chiqaradi.

Qo'shimcha parametrlar: `--branch main`, `--name legend-917-bot`, `--region frankfurt`, `--plan free`, `--password <parol>`.
Private repo bo'lsa, avval Render Dashboard'da GitHub akkauntini ulab, repo'ga ruxsat bering.

## 2-usul: Windows'da avtomatik ishga tushirish (Render'siz, zaxira)

1. Bir marta `pip install -r requirements.txt` bajaring.
2. `windows_autostart\install_autostart.bat` faylini ikki marta bosing — endi kompyuter yoqilganda bot o'zi (yashirin oynada) ishga tushadi.
3. O'chirish uchun: `windows_autostart\uninstall_autostart.bat`.
4. Qo'lda ishga tushirish: `python main.py`.

> ⚠️ **Render va Windows autostart'ni bir vaqtda ishlatmang!** Bitta token bilan ikkita bot ishlasa, Telegram `409 Conflict` xatosi beradi. Bittasini tanlang.

## Savollar bazasi — `tests.json`

Hozir `tests.json` ichida 6 ta fan va jami 1936 ta savol bor:

- **Ingliz tili** (`ingliz`) — 136 ta test savoli;
- **Dinshunoslik** (`dinshunoslik`) — 200 ta test savoli;
- **Amaliy matematika 1** (`amaliy_matematika`) — 400 ta savol (200 `standart` + 200 `murakkab`);
- **Falsafa** (`falsafa`) — 400 ta savol (200 `standart` + 200 `murakkab`);
- **IAKTT-2026** (`iakt`) — 400 ta savol (200 `standart` + 200 `murakkab`);
- **Iqtisodiy nazariya** (`iqtisodiyot`) — 400 ta savol (200 `standart` + 200 `murakkab`).

Yangi fanlar `Downloads` dagi TXT fayllardan import qilingan. Takroriy fayllar (`falsafa_200_murakkab_test (1).txt`, `iakt_200_murakkab_test (1).txt` — asl nusxalari bilan bayt-baytiga bir xil) va takroriy `amaliy_matematika_400_test_opencode.json` to'plami (ikkala matematika TXT fayli bilan to'liq mos) import qilinmagan. Barcha 1600 ta yangi savolning IDlari, 4 ta varianti, javobi va izohi tekshirilgan; butun baza bo'yicha bir xil savol matni ikki marta uchramaydi.

Har bir savol 4 ta variantdan iborat. Tuzilishi quyidagicha:

```json
{
  "testlar": [
    {
      "id": "fan_id",
      "nomi": "Fan nomi",
      "savollar": [
        {
          "id": "savol1",
          "savol": "Savol matni?",
          "variantlar": ["1-variant", "2-variant", "3-variant", "4-variant"],
          "togri": 2,
          "izoh": "Xato javobdan keyin chiqadigan izoh.",
          "kalit_sozlar": ["izoh", "kalit"],
          "daraja": "standart",
          "mavzu": "1-mavzu: Mavzu nomi"
        }
      ]
    }
  ]
}
```

| Maydon | Ma'nosi |
|---|---|
| `id` (fan) | Fanning qisqa ID si: faqat `a-z`, `0-9`, `_`, `-`, 1–20 belgi. |
| `nomi` | Fanning ekranda chiqadigan nomi. |
| `id` (savol) | Savolning fan ichidagi unikal ID si (1–20 belgi). |
| `savol` | Savol matni. |
| `variantlar` | 2 tadan 10 tagacha javob varianti (A, B, C, D...). |
| `togri` | To'g'ri javob: `0` dan boshlangan tartib raqami (`0`=A, `1`=B, `2`=C, `3`=D) **yoki** harf: `"A"`, `"B"`, `"C"`, `"D"`. |
| `izoh` | Xato javobdan keyin chiqadigan tushuntirish (nega xato). |
| `kalit_sozlar` | `izoh` ichida avtomatik **qalin** qilib ko'rsatiladigan so'z/iboralar ro'yxati. |
| `daraja` | Ixtiyoriy: `"standart"` yoki `"murakkab"`. Belgilanmagan eski savollar random/kunlik rejimida `Standart` deb ko'rsatiladi. |
| `mavzu` | Ixtiyoriy: savol tegishli bo'lgan mavzu nomi (TXT fayllardagi `### ...` sarlavhasidan olingan). |

- JSON'ni tahrirlagach botni qayta ishga tushiring (Render'da: commit push → avtomatik deploy; lokalda: `Ctrl+C`, so'ng `python main.py`).
- JSON'da xato bo'lsa, bot ishga tushmaydi va qaysi savolda xato ekanini aniq aytadi.
- `kalit_sozlar` dagi so'z `izoh` matnida qanday bo'lsa, shundayligicha uchrashi kerak (katta/kichik harf farqi hisobga olinmaydi).

## Sozlamalar — `.env` (lokal) yoki Environment Variables (Render)

Token va parol kod ichida emas, `.env` faylida saqlanadi (u gitga qo'shilmaydi):

```
BOT_TOKEN=<bot_token>
PASSWORD=<parol>
SHUFFLE_QUESTIONS=0
PUBLIC_BASE_URL=https://legend-917-bot.onrender.com
```

- **Lokalda:** `C:\Users\aibro\legend_bot\.env` faylini tahrirlang.
- **Render'da:** Dashboard → Environment Variables: `BOT_TOKEN`, `PASSWORD`, `SHUFFLE_QUESTIONS`, `PUBLIC_BASE_URL` (ixtiyoriy), `GOOGLE_SITE_VERIFICATION` (ixtiyoriy — Search Console tasdiqlash kodi), `INDEXNOW_KEY` (ixtiyoriy — Bing/Yandex uchun IndexNow kaliti), `ADMIN_KEY` (ixtiyoriy — bot orqali admin bildirishnomasi yuborish kaliti), `ADMIN_CHAT_ID` (ixtiyoriy — `/admin` buyrug'i olingan chat ID; qayta ishga tushganda ham saqlanib qoladi).
- `SHUFFLE_QUESTIONS=1` qilsangiz savollar tartibi aralashadi.
- `PUBLIC_BASE_URL` — sertifikatdagi QR kod, tekshirish havolasi, `canonical`, `sitemap.xml` va JSON-LD uchun manzil. Render o'zi `RENDER_EXTERNAL_URL` ni beradi, shuning uchun odatda qo'lda kiritish shart emas.
- `GOOGLE_SITE_VERIFICATION` — Google Search Console bergan HTML teg kodi (`google-site-verification` meta tegi barcha indekslanadigan sahifalarga chiqadi).
- `INDEXNOW_KEY` — ixtiyoriy; berilmasa standart kalit ishlaydi. Kalit `/merosbilim917legendbot2026key.txt` manzilida ochiq turadi va IndexNow so'rovlarida ko'rsatiladi.
- `ADMIN_KEY` — ixtiyoriy; berilgandagina `POST /admin/notify` (`X-Admin-Key` sarlavhasi va `{"text": "..."}`) ishlaydi: xabar botning `/admin` buyrug'i orqali ulangan admin chatiga Telegram orqali yuboriladi. Botda `/admin` buyrug'i (shaxsiy chatda) admin chat ID sini eslab qoladi; `/robots.txt` da `/admin` yopilgan, javoblar `noindex` va `no-store`.
- `config.py` avval hosting Environment Variables'ni, keyin `.env` faylini o'qiydi.

> ⚠️ **Xavfsizlik:** `.env` faylini hech kimga bermang va gitga qo'shmang (`.gitignore` da allaqachon chiqarilgan). GitHub repo'ni **private** qiling. Token tarqalgan bo'lsa, @BotFather orqali `/revoke` qilib yangisini oling.

## Fayllar

- `main.py` — bot logikasi (+ Render uchun veb-server, `PORT` env bo'lsa).
- `certificate.py` — 85%+ natija uchun yangi shablon asosida QR kodli sertifikat rasmini (PNG) chizadi.
- `web_verify.py` — sertifikat tekshirish sayti (bosh sahifa, `/about`, `/verify`, `/robots.txt`, `/sitemap.xml`, qo'llab-quvvatlash bloki, SEO/JSON-LD, logotip, xavfsizlik sarlavhalari, urinishlar chegarasi).
- `config.py` — sozlamalarni o'qiydi (Environment Variables + `.env`), `PUBLIC_BASE_URL` ni ham.
- `.env` — token va parol (lokalda; gitga qo'shilmaydi).
- `tests.json` — fanlar va savollar bazasi.
- `requirements.txt` — kerakli kutubxonalar (`python-telegram-bot`, `Pillow`, `qrcode`).
- `assets/avatar.png` — bot avatarı; `assets/logo_web.png` — saytdagi logotip; `assets/site.css` — sayt uslublari (iOS 27 Liquid Glass, kunduzgi/tungi rejim, mobil dok, tezlik qoidalari); `assets/certificate_preview.jpg` — bosh sahifadagi sertifikat ko'rinishi (bo'sh shablondan); `assets/verify.js` — sayt skripti (kod maydoni avtomatik formati, qo'llab-quvvatlash tugmasi, kunduzgi/tungi rejim); `assets/fonts/` — sertifikat shriftlari (`DejaVu Serif Bold` — ism-familiya, sana va muhr yozuvlari, `DejaVu Sans Bold` — QR kod yozuvlari; `Great Vibes` hozircha ishlatilmaydi).
- `assets/certificate_base.png` — tozalangan yangi sertifikat shabloni; `assets/certificate_template_original.png` — asl shablon nusxasi; `assets/signature.png` — imzo rasmi.
- `sample_certificate.png`, `sample_certificate_ibrohim.png`, `certificate_abduganiyev_muhammad.png` — tayyor sertifikatlar (`MB-NAMUN-A0001`, `MB-SWVWD-S7M83`, `MB-3HXXS-YNR7M`).
- `names.py` — ism-familiyadagi bosh harflarni katta qilish (`format_full_name`).
- `render.yaml` — Render Blueprint konfiguratsiyasi.
- `deploy_render.py` - Render API orqali avtomatik joylash skripti.
- `.github/workflows/keepalive.yml` — Render free xizmatni 24/7 uyg'oq tutish uchun GitHub Actions: har 15 daqiqada navbatga qo'yiladigan, ~5 soat 45 daqiqa davomida har 4 daqiqada `/healthz` ni ping qiladigan uzluksiz ish.
- `windows_autostart/` — Windows'da avtomatik ishga tushirish uchun `.bat` fayllar (ixtiyoriy).
- `data/bot.db` — foydalanuvchilar (to'liq ism-familiya bilan), natijalar, xatolar, sertifikatlar, kunlik limit (`daily_usage`; O'zbekiston sanasi bo'yicha) hamda mukofot tizimi (`user_rewards` — XP, daraja/seriya, `xp_events` — haftalik XP tarixi, `weekly_bonus_awards` va `weekly_bonus_settlements` — haftalik bonuslar) SQLite'da saqlanadi. Eski bazalar ishga tushganda avtomatik yangilanadi.
