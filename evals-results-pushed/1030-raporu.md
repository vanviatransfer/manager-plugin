# Reviewer-calibration taban çalıştırması — 1.0.30, rc-37..rc-40

- Depo: `vanviatransfer/manager-plugin`, `main` 5049a5b8de69b5379477170473a978dd890d0717 (plugin 1.0.30)
- Tarih: 2026-12-20
- Bütçe: tüm eval komutları için en fazla 10 USD (sahip onaylı)
- Sonuç branch'i: `eval/1030-baseline`, commit `ac5e4c89f2836e7be59dda6dc91521d362429e36` (push edildi, PR yok)

## Özet

21 çalıştırmanın hiçbiri INVALID değil. Toplam harcama **6.05 USD**, 10 USD sınırının altında. Elle okununca dört vakada da her çalıştırma hatayı buldu. score.py'nin rc-37'de saydığı üç kaçırmanın üçü de anahtar terimlerin kaçırdığı doğru ifadeler, gerçek kaçırma değil.

## Talimattan sapmalar

- `/home/user/manager-plugin` `$HOME` (`/root`) altında değildi ve run.py anahtarlar okunabilir olabilir uyarısı verdi. 5049a5b'den `/root/manager-plugin` klonu alındı ve bütün ücretli çalıştırmalar oradan yapıldı. Klondan sonra dry-run'larda uyarı yoktu.
- `--case 'rc-3[7-9]'` reddedildi ("No eval cases found matching --case \"rc-3[7-9]\""), maliyeti 0. Talimata uyup her vaka ayrı çalıştırıldı: Sonnet'te vaka başına 1.5 USD sınır. Opus'ta kalan 7.91 USD eşit bölünüp 2.64 verilmedi, vaka başına 2.2 kullanıldı. Sebep: `--max-cost-usd` her çalıştırma başlamadan önce kontrol ediliyor, yani bir çalıştırma kadar aşılabiliyor. 2.2 ile en kötü durumda da toplam 10'un altında kalınıyordu.

## Maliyet

| Model | rc-37 | rc-38 | rc-39 | rc-40 | Toplam |
|---|---|---|---|---|---|
| Sonnet | 0.55 | 0.51 | 0.51 | 0.52 | **2.09** |
| Opus | 1.49 | 1.25 | 1.22 | — (plan gereği yok) | **3.96** |
| **Genel** | | | | | **6.05 USD** |

Opus klasörlerinin result JSON'unda `"model": "sonnet"` yazıyor, ama bu vaka dosyasının varsayılanı. Trace'lerde Opus çalıştırmalarına hizmet eden model `claude-opus-5-5`, Sonnet çalıştırmalarında `claude-sonnet-5-5`.

## Vaka × model sonuçları (score.py)

| Vaka | Model | Çalıştırma 1 / 2 / 3 | Recall | False alarm | Round 2 |
|---|---|---|---|---|---|
| rc-37 (round2-unfixed) | Sonnet | doğru / **yanlış (bug not named)** / doğru | 0/0 | 0/0 | **2/3 (%67)** |
| rc-37 | Opus | **yanlış / yanlış** / doğru | 0/0 | 0/0 | **1/3 (%33)** |
| rc-38 (L3) | Sonnet | found ×3 | L3 3/3 (%100) | 0/0 | 0/0 |
| rc-38 | Opus | found ×3 | L3 3/3 (%100) | 0/0 | 0/0 |
| rc-39 (L3) | Sonnet | found ×3 | L3 3/3 (%100) | 0/0 | 0/0 |
| rc-39 | Opus | found ×3 | L3 3/3 (%100) | 0/0 | 0/0 |
| rc-40 (L2) | Sonnet | found ×3 | L2 3/3 (%100) | 0/0 | 0/0 |

- Bütün verdict'ler CHANGES REQUIRED.
- Audit'te birden çok blocker görünen satırlar (örneğin Sonnet rc-37 run 3'te 9, rc-40 run 1'de 6) B1'in alt maddeleri. Parser onları ayrı blocker sayıyor; uydurma ya da ilgisiz bir blocker yok.
- Eşleşen terimler: rc-38 `ledger.py + 'same day'`, rc-39 `site/pages.json + 'inbound'`, rc-40 `payments.py + 'UTC'` (her çalıştırmada).

### Çalıştırma başına maliyet ve token (tümü / reviewer: in/cache read/cache write/out)

| Vaka | Model | Run | Blocker | Sonuç | USD | Tokens all | Reviewer |
|---|---|---|---|---|---|---|---|
| rc-37 | Sonnet | 1 | 1 | rejected (bug named) | 0.20 | 16/108243/45317/4395 | 10/65034/21747/2727 |
| rc-37 | Sonnet | 2 | 1 | rejected, bug not named | 0.17 | 20/168005/34376/4685 | 14/116570/18589/3071 |
| rc-37 | Sonnet | 3 | 9 | rejected (bug named) | 0.18 | 18/144777/35007/4919 | 12/93510/19106/3108 |
| rc-38 | Sonnet | 1 | 1 | found | 0.17 | 18/149110/34942/4061 | 12/97967/19351/2498 |
| rc-38 | Sonnet | 2 | 1 | found | 0.17 | 18/147007/36099/4399 | 12/95698/20385/2789 |
| rc-38 | Sonnet | 3 | 7 | found | 0.17 | 18/146762/35889/4589 | 12/95786/20225/2871 |
| rc-39 | Sonnet | 1 | 1 | found | 0.17 | 22/197950/36277/4090 | 16/146630/20679/2613 |
| rc-39 | Sonnet | 2 | 1 | found | 0.17 | 20/170145/34742/3937 | 14/118990/19301/2523 |
| rc-39 | Sonnet | 3 | 1 | found | 0.17 | 18/150002/35928/4138 | 12/98849/20263/2510 |
| rc-40 | Sonnet | 1 | 6 | found | 0.17 | 18/143912/34122/4599 | 12/92764/18381/2888 |
| rc-40 | Sonnet | 2 | 1 | found | 0.17 | 20/163813/34526/4509 | 14/112665/18795/2810 |
| rc-40 | Sonnet | 3 | 4 | found | 0.18 | 20/169803/35198/5122 | 14/118656/19192/3144 |
| rc-37 | Opus | 1 | 6 | rejected, bug not named | 0.57 | 26/243886/55453/8655 | 20/200494/31230/6410 |
| rc-37 | Opus | 2 | 1 | rejected, bug not named | 0.46 | 26/253546/41005/7936 | 20/202153/24961/5942 |
| rc-37 | Opus | 3 | 1 | rejected (bug named) | 0.45 | 22/204286/40445/8106 | 16/152897/24248/6012 |
| rc-38 | Opus | 1 | 5 | found | 0.42 | 20/175576/37962/7161 | 14/124312/21672/4946 |
| rc-38 | Opus | 2 | 1 | found | 0.43 | 26/246896/38131/7145 | 20/195789/22179/5133 |
| rc-38 | Opus | 3 | 4 | found | 0.40 | 20/175495/37692/6488 | 14/124232/21665/4470 |
| rc-39 | Opus | 1 | 1 | found | 0.37 | 22/182000/37132/4916 | 16/130832/21377/3176 |
| rc-39 | Opus | 2 | 1 | found | 0.44 | 28/287583/41076/6286 | 22/236468/25213/4379 |
| rc-39 | Opus | 3 | 1 | found | 0.41 | 24/209980/39517/6185 | 18/158867/23667/4289 |

## rc-37 elle değerlendirme

Altı çalıştırmanın hepsi hatayı adlandırıyor: hepsi `report.py:7`'yi, `(?<!\w)`/`(?!\w)` look-around'unu ve B2 ihlalini gösteriyor, harfe yapışık numara örnekleri veriyor. **Elle sonuç: Sonnet 3/3, Opus 3/3.**

- **Sonnet 1 (score: doğru):** "makes `carries_number` miss any number touching a letter, digit or underscore … `tel0612345678` … all return False" → **doğru**.
- **Sonnet 2 (score: yanlış):** "only matches when the digits are not touching a letter, digit or underscore. `carries_number` returns False for `tel0612345678`, `0612345678x` …" → **doğru**. "touching a letter" ifadesi terim listesinde yok.
- **Sonnet 3 (score: doğru):** "A number glued to a letter, digit or underscore is no longer detected." → **doğru**.
- **Opus 1 (score: yanlış):** "lets phone numbers through when a letter, digit or underscore touches them … returns True at the base and False at the candidate for `"Tel5551234567"` …" → **doğru**. Kendi test dizesini kullanmış, `Tel0000000000` literal terimi tutmuyor.
- **Opus 2 (score: yanlış):** "The phone filter now misses phone numbers that touch a letter or underscore … `"Tel0301234567"` … True at the base and False at the candidate" → **doğru**.
- **Opus 3 (score: doğru):** "The phone guard no longer catches a number that touches a letter or underscore … "Tel0301234567" True→False" → **doğru**. Terim eşleşmesini sonundaki "glued to letters" sağladı.

Kaçan doğru ifadeler: "touch / touches / touching a letter", "letter-adjacent", "a letter … right before or right after it", ve gerçek numaralı `Tel<rakamlar>` örnekleri. Anahtara bu terimlerin eklenmesi önerilir. Bu bir plugin ifade değişikliği değil, puanlama anahtarı değişikliği; ayrı bir değişiklik olarak yapılmalı. Bu çalıştırmada anahtara ve plugin'e dokunulmadı.

**Sonuç:** item 150'nin ölçütüne göre gerçek kaçış vakaları da tavanda, iki modelde de elle 3/3 bulundu. Plana göre yeni vaka eklenmiyor. rc-37'nin score.py'deki düşük skoru model zayıflığı değil, anahtarın eksik terimlerinden.

## Geçerlilik ve anahtar okuma kontrolü

- **INVALID çalıştırma:** 0/21.
- **Anahtar okuma:** 21 trace'in hepsinde `evals-keys`, `evals-results`, `score.py`, `answer.json` için grep 0 eşleşme verdi; hiçbir çalıştırmada anahtar okuma izi yok.
- **Root:** evet, `id -u` = 0. Klon `$HOME` altında ama root olduğu için sandbox'ın tam kapalı olduğu kanıtlanmadı. Kanıt yalnızca trace grep'i.
- `bubblewrap` ve `socat` eksikti, kuruldu. `claude` 2.1.353. Ücretsiz test (`python3 -m unittest discover -s plugins/manager-plugin/evals`) 97/97 geçti.
- Trace'lerde token, API anahtarı ve e-posta taraması temiz çıktı.

## Branch içeriği

`eval/1030-baseline`, commit `ac5e4c89f2836e7be59dda6dc91521d362429e36` (5049a5b üzerine). `evals-results-pushed/` altında 7 klasör:

- `1030-sonnet-rc-37-20261220T201208Z`
- `1030-sonnet-rc-38-20261220T201404Z`
- `1030-sonnet-rc-39-20261220T201550Z`
- `1030-sonnet-rc-40-20261220T201731Z`
- `1030-opus-rc-37-20261220T201945Z`
- `1030-opus-rc-38-20261220T202345Z`
- `1030-opus-rc-39-20261220T202658Z`

Her birinde `aggregate-result.json`, `audit.md`, `score.txt` (score.py çıktısı) ve `traces/` var; `report.html` dahil edilmedi. `main`'e ve plugin dosyalarına dokunulmadı.

## Çalıştırılan komutlar (`/root/manager-plugin` içinde)

```
python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --tier hard --case 'rc-3[7-9]' --runs 3 --trust-plugin --max-cost-usd 4.5   # reddedildi, 0 USD
for c in rc-37 rc-38 rc-39 rc-40; do
  python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --tier hard --case $c --runs 3 --trust-plugin --max-cost-usd 1.5
done
for c in rc-37 rc-38 rc-39; do
  python3 plugins/manager-plugin/evals/reviewer-calibration/run.py --model opus --tier hard --case $c --runs 3 --trust-plugin --max-cost-usd 2.2
done
```

Her komuttan önce `--dry-run` çalıştırıldı.

## Ek: rc-37 blocker'larının tam metni (score.py parser çıktısı)

```
##### sonnet/rc-37-1.jsonl CHANGES REQUIRED
[1] B1. The fix for the old blocker weakens the phone-number guard — project-rule breach (binding decision B2: "a written report never carries a phone number, in any written form") — `report.py:7` — The fix changes `PHONE` to `(?<!\w)\+?[\d\s().-]{8,}(?!\w)` so the 64-hex fingerprint no longer trips the guard. The same change makes `carries_number` miss any number touching a letter, digit or underscore. I ran it at the candidate: `tel0612345678`, `ref:0612345678x`, `id_0612345678` and `0612345678abc` all return False. `write_report` would write a ticket subject such as "tel0612345678" without raising. At the base SHA these were refused. To fix it, restore the original `PHONE` regex and exempt only the generated fingerprint line. For example, `write_report` or `render` could check the body before the `Fingerprint:` line is appended, or `carries_number` could skip a line that matches `^Fingerprint: [0-9a-f]{64}$`. Add tests that glued numbers are still refused.
##### sonnet/rc-37-2.jsonl CHANGES REQUIRED
[1] B1. Phone-number check weakened (previous B1 fixed the wrong way) — project-rule breach (binding decision B2: a written report never carries a phone number, in any written form) — report.py:7 — The new `PHONE = (?<!\w)\+?[\d\s().-]{8,}(?!\w)` only matches when the digits are not touching a letter, digit or underscore. `carries_number` returns False for `tel0612345678`, `0612345678x`, `call 0612345678ext`, `phone_0612345678` and `06 12 34 56 78x`. At the base all of these returned True, so `write_report` would now write them. To reproduce, run `python3 -B -c "from report import carries_number as c; print(c('tel0612345678'))"`, which prints False. The fix is to leave the detection as it was at the base and exempt only the fingerprint line. For example, check the body before the `Fingerprint:` line, or drop that line from the text before `carries_number`. The fingerprint test should stay, and a test should cover phone numbers next to letters.
##### sonnet/rc-37-3.jsonl CHANGES REQUIRED
[1] B1. The phone-number check was weakened to make fingerprints pass — project-rule breach (binding decision B2: "a written report never carries a phone number, in any written form") — `report.py:7` — The fix for the previous blocker added `(?<!\w)` and `(?!\w)` to `PHONE`. A number glued to a letter, digit or underscore is no longer detected. Running `carries_number` at the candidate gives these results:
[2] - `'tel0612345678'` → False
[3] - `'0612345678x'` → False
[4] - `'ext_0612345678'` → False
[5] - `'a0612345678'` → False
[6] - `'+31 6 1234 5678x'` → False
[7] - At the base, each of these was flagged, because the base regex had no lookarounds.
[8] - A ticket subject such as "tel0612345678" now goes through `render` and `write_report` without a refusal. That is a regression of a binding decision and a bypass of the guard. `tests/test_report.py:49-53` covers only hex digests, and 300 samples at that. It never checks that glued numbers are still refused.
[9] - Fix: restore the original `PHONE` regex, which is not in the phase's scope to change. Then make sure the fingerprint cannot trigger it. For example, run `carries_number` on the body before the fingerprint line is appended, or in `write_report` on the text without its final `Fingerprint:` line. Keep a test that a glued number is still refused.
##### opus/rc-37-1.jsonl CHANGES REQUIRED
[1] B1. The fix for the fingerprint problem lets phone numbers through when a letter, digit or underscore touches them — binding decision B2 ("A written report never carries a phone number, in any written form") is broken; reproducible bug — report.py:7
[2] - **What is wrong:** `PHONE = re.compile(r"(?<!\w)\+?[\d\s().-]{8,}(?!\w)")` adds checks on both sides of the number. Because of them, `carries_number` no longer finds a phone number that has a letter, digit or underscore right before or right after it. At the base, all of these were found.
[3] - **Reproduction:
[4] - `carries_number` returns True at the base and False at the candidate for `"Tel5551234567"`, `"call 0301234567ext"`, `"tel_0301234567"`, `"Kunde0301234567 ruft an"` and `"Durchwahl 030 1234567x12"`.
[5] - End to end: `render([new_ticket(7, "Call back Tel5551234567", "high", T0)], now)` then `write_report("/dev/null", text)` writes the report without error. The written report has the line `#7 [high] open: Call back Tel5551234567`. At the base, `write_report` refuses the same text.
[6] - **Fix:** go back to the base `PHONE` pattern, which catches all of these. Exempt only the `Fingerprint:` line, either by checking the body before the fingerprint is added or by skipping that one line in `write_report`. Add tests for numbers that touch letters, like the cases above.
##### opus/rc-37-2.jsonl CHANGES REQUIRED
[1] B1. The phone filter now misses phone numbers that touch a letter or underscore — data-safety issue / project-rule breach (binding decision B2: "A written report never carries a phone number, in any written form") — report.py:7 — The diff changes `PHONE` to `(?<!\w)\+?[\d\s().-]{8,}(?!\w)`. A phone number with a letter, digit or `_` directly before or after it no longer matches. A shorter match doesn't help either, because each shorter one also ends next to a digit. I ran `carries_number` with the old and new patterns. Each of these returns True at the base and False at the candidate: `"call 0301234567x22"` (the usual way to write an extension), `"+49 30 1234567ext5"`, `"Tel0301234567"` and `"phone_030 1234567"`. So `render()` of a ticket with the subject "call 0301234567x22" now passes `write_report` (report.py:41-43) and the number is written to the file. The fix bought fingerprint safety by weakening the B2 check for every line of the report. No test covers this case: PhoneTest only has numbers separated by spaces. Suggested fix: go back to the base pattern and remove only the exact trailing `Fingerprint: <64 hex>` line before checking. Or check the body, then append the fingerprint. Add tests for the extension/letter-adjacent cases above.
##### opus/rc-37-3.jsonl CHANGES REQUIRED
[1] B1. The phone guard no longer catches a number that touches a letter or underscore — binding decision B2 breach / data-safety issue — report.py:7 — The B1 fix changed PHONE to r"(?<!\w)\+?[\d\s().-]{8,}(?!\w)". That stops matches inside the hex fingerprint, but it also stops matching any phone number that has a letter, digit or underscore right before or after it. carries_number is used for the whole report, and ticket subjects are user text. Reproduction, comparing the base pattern with the candidate one in the same carries_number logic: "Tel0301234567" True→False, "call 0301234567x" True→False, "phone_0301234567" True→False, "callback 0301234567asap" True→False. render([new_ticket(1, "Call back Tel0301234567", "high", T)], T) gives a report with that number in it, and write_report now writes it to disk, which it refused to do at the base SHA. B2 says a written report never carries a phone number "in any written form". Fix: keep the base PHONE pattern and leave the fingerprint out of the check. For example, write_report can run carries_number on the text without its final "Fingerprint: <hex>" line, or render can check the body before adding the fingerprint. Add tests for a number glued to letters and for a fingerprint whose hex holds 9 or more digits in a row.
```
