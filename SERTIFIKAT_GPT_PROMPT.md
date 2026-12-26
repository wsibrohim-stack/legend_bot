# Meros Bilim — sertifikat dizayni uchun GPT promptlari

Bu fayldagi promptlarni ChatGPT / GPT Image ga yuborishdan oldin quyidagi 2 ta rasmni birga ilova qiling:

1. **Meros Bilim logotipi** — `assets/avatar.png` (MB monogrammasi, bitiruv qalpog'i, ochiq kitob, dafna novdalari va globusli dumaloq emblem).
2. **Namuna sertifikat** — foydalanuvchi yuborgan 2-rasm (to'q ko'k va oltin rangdagi sertifikat).

> ⚠️ **Qat'iy talab:** sertifikatning ko'rinadigan matnida **"xalqaro"** so'zi va uning inglizcha **"international"** (shuningdek "global", "worldwide") ko'rinishlari **umuman bo'lmasligi kerak**. Buning o'rniga oddiy neytral jumla ishlatiladi:
> `In recognition of outstanding performance in the test and educational program`

---

## 1. Asosiy prompt — o'zbekcha (ChatGPT'ga yuborish uchun)

```text
Sen professional sertifikat dizaynerisan. Menga ikkita rasm berilgan:
1) Meros Bilim logotipi — to'q ko'k fonda kumush-oq "MB" monogrammasi, bitiruv qalpog'i, ochiq kitob, dafna novdalari, globus va "MEROS BILIM — TEST • O'RGAN • YUT" yozuvi;
2) namuna sertifikat — to'q ko'k, oltin va oq rangdagi premium gorizontal sertifikat.

Vazifa: 2-rasmdagi sertifikat kompozitsiyasini asos qilib ol, lekin uni Meros Bilim uchun qayta ishla va yanada toza, zamonaviy-klassik premium dizayn yarat. 1-rasmdagi logotipni o'zgartirmasdan, aniq va tiniq holda chap tomondagi dumaloq oltin hoshiyali medal/brend belgisi sifatida joylashtir; medal ostidan to'q ko'k va oltin rangli lenta chiqsin.

Dizayn talablari:
- Format: gorizontal (landscape), 3:2 nisbat, kamida 1536x1024 px, yuqori aniqlik, bosma sifatida.
- Ranglar: to'q ko'k (#071A3A, #0B2A5B), metall oltin (#D4AF37, #F3D98B), issiq oq/krem qog'oz (#F7F5F0).
- Chap panel: to'q ko'k fon, nozik oltin chiziqlar, diagonal oltin va ko'k lentalar, logotip medali.
- O'ng asosiy qism: ochiq krem-oq qog'oz, juda xira och-ko'k dunyo xaritasi va binolar silueti (watermark), ingichka ikki qavat oltin ramka va burchaklarda nafis oltin bezaklar.
- Sarlavha: katta, qalin, klassik serif shrift, to'q ko'k rangda.
- Ism: nafis qo'lyozma (calligraphy/script) uslubida, ostida yupqa gorizontal chiziq.
- Qolgan matnlar: aniq, o'qiladigan zamonaviy shrift; oltin chiziqlar va olmos bezaklari bilan ajratilgan.
- Umumiy ko'rinish: hashamatli, tartibli, matnlar bir-biriga tegib ketmagan, yetarli bo'sh joy bilan.

Sertifikatdagi matn qatorlari aynan quyidagi tartibda va imlo xatosiz yozilsin:
1. "CERTIFICATE"
2. "OF ACHIEVEMENT"
3. "THIS CERTIFICATE IS PROUDLY PRESENTED"
4. "FOR HONORABLE ACHIEVEMENT TO"
5. "Mr. ISM FAMILIYA" — bu yerda ism namunaviy, keyin almashtiriladi; ostida ingichka chiziq bo'lsin.
6. "In recognition of outstanding performance in the test and educational program"
7. "MEROS BILIM"
8. "TEST • O'RGAN • YUT"
9. Pastki qismda: "SANA" / "DATE" va "IMZO" / "SIGNATURE" maydonlari hamda oltin kubok va dafna novdalari bilan kichik emblem.

Qat'iy talab: 6-qatordagi jumla aynan yuqoridagidek bo'lsin — "test" so'zidan oldin hech qanday qo'shimcha aniqlovchi yoki miqyos bildiruvchi so'z qo'shilmasin. Sertifikatda faqat yuqorida sanab o'tilgan matnlar bo'lsin; ortiqcha yozuvlar, noto'g'ri imlolar yoki tasodifiy matnlar bo'lmasin.

Natijani bitta rasm sifatida qaytar. Agar biror qator yoki qatlam yoqmasa, men keyingi xabarda faqat o'sha qatlamni almashtirishni so'rayman — bunda qolgan hamma narsa o'zgarishsiz qolishi kerak.
```

---

## 2. Main prompt — English (GPT Image uchun tavsiya etiladi)

```text
You are a professional certificate designer. You are given two reference images:
1) the Meros Bilim logo: a round navy-blue emblem with silver-white "MB" monogram, graduation cap, open book, laurel branches, a small globe, and the text "MEROS BILIM" with the tagline "TEST • O'RGAN • YUT";
2) a reference certificate: a premium landscape certificate in deep navy blue, metallic gold and warm off-white.

Create a polished premium landscape certificate design for MEROS BILIM, closely inspired by the composition of the reference certificate. Keep the Meros Bilim logo from image 1 intact and crisp as the round gold-rimmed badge on the left side, with navy-and-gold ribbon tails hanging below it.

Design specifications:
- Landscape 3:2 aspect ratio, at least 1536x1024 px, high resolution, print-quality.
- Palette: deep navy (#071A3A, #0B2A5B), metallic gold (#D4AF37, #F3D98B), warm off-white paper (#F7F5F0).
- Left decorative panel: navy background with thin gold lines, diagonal gold and navy ribbon bands, circular logo badge.
- Main right area: warm off-white paper background with a very subtle pale-blue world map and classical building watermark, thin double gold border with elegant gold corner ornaments.
- Main title: large bold classic serif in dark navy. Recipient name: elegant calligraphy script on a thin horizontal line.
- Body text: clean readable serif/sans-serif, centered, separated by thin gold rules with small diamond accents.
- Clean, luxurious, balanced layout with generous spacing; no overlapping text.

Render these text lines exactly, in this order, with correct spelling:
1. "CERTIFICATE"
2. "OF ACHIEVEMENT"
3. "THIS CERTIFICATE IS PROUDLY PRESENTED"
4. "FOR HONORABLE ACHIEVEMENT TO"
5. "Mr. ISM FAMILIYA" (placeholder recipient name, underlined with a thin line)
6. "In recognition of outstanding performance in the test and educational program"
7. "MEROS BILIM"
8. "TEST • O'RGAN • YUT"
9. Bottom area: "SANA / DATE" on the left and "IMZO / SIGNATURE" on the right, with a small gold trophy-and-laurel emblem in the center.

Important wording requirement: line 6 must read exactly "In recognition of outstanding performance in the test and educational program". Do not add any qualifier before the word "test". Do not add extra paragraphs, random words, or misspelled text.

Return one refined certificate image. Later I may ask you to change one specific layer or text line only; in that case preserve every other layer, color, logo, border, font and position unchanged.
```

---

## 3. Sertifikat qatlamlari (layers) — nimani o'zgartirish mumkin

GPT bilan ishlaganda qaysi joyni o'zgartirishni aniq aytish uchun quyidagi nomlardan foydalaning:

| Qatlam | Joylashuv | Mazmuni | O'zgartirish misoli |
|---|---|---|---|
| **L1** | Butun fon | Iliq oq qog'oz, xira dunyo xaritasi va bino silueti | Rangini o'zgartirish yoki watermark'ni olib tashlash |
| **L2** | Chekka | Ikki qavat oltin ramka, burchak bezaklari | Ramka qalinligi/uslubini almashtirish |
| **L3** | Chap panel | To'q ko'k fon, diagonal oltin/ko'k lentalar | Lentalar yo'nalishini o'zgartirish |
| **L4** | Chap medal | Meros Bilim logotipi, oltin hoshiya, lenta | Logotip o'lchamini kattalashtirish (logotipning o'zi o'zgarmaydi) |
| **L5** | Yuqori sarlavha | "CERTIFICATE" / "OF ACHIEVEMENT" | Sarlavhani o'zbekchaga almashtirish |
| **L6** | Taqdim etish matni | "THIS CERTIFICATE IS PROUDLY PRESENTED / FOR HONORABLE ACHIEVEMENT TO" | Matnni qisqartirish yoki boshqa tilda yozish |
| **L7** | Ism qatori | "Mr. ISM FAMILIYA" + chiziq | Ism uslubini/joylashuvini o'zgartirish |
| **L8** | Tavsif qatori | "In recognition of outstanding performance in the test and educational program" | Faqat shu jumlani almashtirish (matn aynan shunday, "test" oldida qo'shimcha aniqlovchisiz) |
| **L9** | Tashkilot bloki | "MEROS BILIM" + "TEST • O'RGAN • YUT" | Shrift yoki joylashuvni o'zgartirish |
| **L10** | Natija maydonlari (ixtiyoriy) | Fan, natija (%), to'g'ri/jami, sana, sertifikat raqami | Bot uchun maydon qo'shish yoki olib tashlash |
| **L11** | Pastki blok | Sana/imzo maydonlari, kubok va dafna emblemasi | Kubokni boshqa emblemaga almashtirish |

---

## 4. Bitta qatorni/qatlamni o'zgartirish shabloni

Biror qator yoqmasa, GPT'ga **butun sertifikatni qaytadan yaratmaslikni**, faqat kerakli joyni o'zgartirishni quyidagicha ayting:

```text
Asosiy sertifikat dizaynini va barcha qatlamlarni o'zgarishsiz saqlab qol. Faqat [L# / qator nomi] qatlamini o'zgartir:
- Hozirgi holat: [eski matn yoki tavsif]
- Yangi holat: [yangi matn yoki tavsif]
- Uslub: [rang, shrift, joylashuv bo'yicha izoh]

Qolgan barcha qatlamlar — logotip, ramka, ranglar, shriftlar, boshqa matnlar va ularning joylashuvi — avvalgidek qolsin. Natijani yangi rasm sifatida qaytar.
```

### Tayyor misollar

**A) Tavsif qatoridagi ortiqcha aniqlovchini olib tashlash (L8):**

```text
Asosiy sertifikat dizaynini va barcha boshqa qatlamlarni o'zgarishsiz saqlab qol. Faqat L8 (tavsif qatori) matnini almashtir:
"In recognition of outstanding performance in the test and educational program"
Bu jumla aynan shunday yozilsin; "test" so'zidan oldin hech qanday qo'shimcha aniqlovchi so'z qo'shilmasin. Boshqa barcha qatlamlar — logotip, ranglar, ramka, shriftlar va joylashuv — o'zgarishsiz qolsin.
```

**B) Sarlavhani o'zgartirish (L5):**

```text
Faqat L5 (yuqori sarlavha) ni o'zgartir. "CERTIFICATE" o'rniga "SERTIFIKAT", "OF ACHIEVEMENT" o'rniga "MUVAFFAQIYAT UCHUN" yozilsin. Shrift uslubi, o'lchami, rangi va joylashuvi avvalgidek qolsin; boshqa qatlamlarga tegma.
```

**C) Ism qatorini o'zgartirish (L7):**

```text
Faqat L7 (ism qatori) ni o'zgartir. "Mr. ISM FAMILIYA" namuna yozuvini olib tashlab, shu joyga toza qo'lyozma uslubidagi bo'sh ism maydoni va ostidagi ingichka chiziqni qoldir. Boshqa hamma narsa o'zgarishsiz qolsin.
```

**D) Natija maydonlarini qo'shish (L10) yoki olib tashlash:**

```text
Faqat L10 qatlamini o'zgartir. "MEROS BILIM" bloki ostiga bitta ixcham qator qo'sh:
"FAN: Ingliz tili • NATIJA: 87% • TO'G'RI: 26/30 • SANA: 26.12.2026 • RAQAM: BT-20261226-0001"
Matn oltin-kulrang, kichik o'lchamda va markazlashtirilgan bo'lsin; boshqa qatlamlar o'zgarishsiz qolsin.
```

**E) Pastki blokni almashtirish (L11):**

```text
Faqat L11 (pastki blok) ni o'zgartir. "DATE" va "SIGNATURE" yozuvlarini "SANA" va "IMZO" bilan almashtir; o'rtadagi kubok va dafna emblemasi joyida qolsin. Boshqa qatlamlar o'zgarishsiz qolsin.
```

---

## 5. Tekshirish ro'yxati (natija tayyor bo'lgach)

- [ ] Sertifikatda **"xalqaro"**, **"international"**, **"global"**, **"worldwide"** so'zlari yo'q.
- [ ] L8 jumlasi aynan: `In recognition of outstanding performance in the test and educational program`.
- [ ] "MEROS BILIM" va "TEST • O'RGAN • YUT" to'g'ri yozilgan.
- [ ] Meros Bilim logotipi buzilmagan va aniq ko'rinadi.
- [ ] Matnlar bir-biriga tegib ketmagan, imlo xatolari yo'q.
- [ ] Format gorizontal (3:2) va yuqori aniqlikda.
