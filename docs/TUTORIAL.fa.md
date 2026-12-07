# آموزش ParsLint

> English: [TUTORIAL.md](TUTORIAL.md)

راهنمای گام‌به‌گام از نصب تا یکپارچه‌سازی با CI.

## ۱. نصب

به پایتون ۳٫۹ یا بالاتر نیاز دارید. مخزن را کلون کنید و پکیج را در حالت editable نصب کنید:

```bash
git clone https://github.com/<your-username>/parslint.git
cd parslint
pip install -e .
```

از نصب موفق مطمئن شوید:

```bash
parslint --help
```

## ۲. اجرای اول: حالت بررسی (check)

دستور `check` را روی هر فایل یا پوشه‌ای اجرا کنید. پوشه‌ها به‌صورت بازگشتی برای فایل‌های پشتیبانی‌شده اسکن می‌شوند: Markdown ‏(`.md`، ‏`.mdx`، ‏`.markdown`)، ‏JSON ‏(`.json`) و فایل‌های سورس (`.py`، ‏`.js`، ‏`.ts`، ‏`.tsx`، ‏`.jsx`، ‏`.go`، ‏`.rs`، ‏`.java`، ‏`.sh`، ‏`.yaml`، ‏`.yml`) — در فایل‌های سورس فقط کامنت‌ها بررسی می‌شوند.

```bash
parslint check docs/ locales/fa.json
```

هر یافته با فایل، موقعیت و کد قانون (`FA001` تا `FA006`) گزارش می‌شود. اگر یافته‌ای وجود داشته باشد، کد خروجی دستور صفر نیست و همین ویژگی `check` را برای اسکریپت‌ها و CI مناسب می‌کند.

## ۳. قالب‌های دیگر خروجی

```bash
# گزارش ماشین‌خوان
parslint check docs/ --format json

# حاشیه‌نویسی درون‌خطی در لاگ GitHub Actions
parslint check docs/ --format github
```

## ۴. حالت اصلاح (fix)

```bash
parslint fix docs/ locales/
```

حالت `fix` فایل‌ها را درجا بازنویسی می‌کند. قبل از اجرا روی یک پروژه واقعی، دو نکته را بدانید:

- همیشه روی درخت کاری تمیز گیت اجرا کنید (یا اول کامیت بگیرید) تا بتوانید همه تغییرات را با `git diff` بازبینی کنید.
- فایل‌های JSON به‌صورت کامل و با تورفتگی ۲ فاصله از نو نوشته می‌شوند، نه رشته‌به‌رشته. اگر پروژه‌تان قالب‌بندی دیگری برای JSON دارد، در اجرای اول منتظر یک diff بزرگ باشید.

## ۵. پیکربندی: `.parslint.json`

ParsLint به‌صورت پیش‌فرض فایل `.parslint.json` را از پوشه جاری می‌خواند (با `--config` می‌توانید مسیر دیگری بدهید). تک‌تک قوانین قابل روشن/خاموش کردن‌اند و می‌توانید الگوهای نادیده‌گرفتن اضافه کنید:

```json
{
  "fix_arabic_chars": true,
  "fix_zwnj_prefix": true,
  "fix_zwnj_suffix": true,
  "fix_punctuation": true,
  "fix_extra_spaces": true,
  "convert_digits_to_persian": false,
  "ignore_patterns": [".git", "node_modules", "vendor"]
}
```

کلیدهای ناشناخته در فایل پیکربندی نادیده گرفته می‌شوند، پس استفاده از یک فایل پیکربندی مشترک بین نسخه‌ها امن است.

## ۶. GitHub Actions

مخزن یک اکشن کامپوزیت آماده در `action.yml` دارد. در ورک‌فلو خودتان این‌طور از آن استفاده کنید:

```yaml
name: Persian docs lint
on: [push, pull_request]
jobs:
  parslint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <your-username>/parslint@main
        with:
          path: "docs locales"
          mode: "check"
```

## ۷. مشکلات رایج

- **خطای `parslint: command not found`** — یا پکیج نصب نشده، یا پوشه اسکریپت‌های پایتون در `PATH` نیست. محیط مجازی‌ای را که در آن نصب کرده‌اید فعال کنید و `pip install -e .` را دوباره داخل مخزن اجرا کنید.
- **یک بلوک کد یا لینک «اصلاح» شده است** — برای بلوک‌های کد حصاردار و URLها در Markdown نباید چنین شود؛ اگر شد، با یک مثال حداقلی issue باز کنید. کد درون‌خطی با بک‌تیک در بعضی جایگاه‌ها متن حساب می‌شود؛ کد واقعی را در بلوک حصاردار بگذارید.
- **diff بزرگ JSON بعد از `fix`** — در اجرای اول طبیعی است (بازنویسی کامل فایل؛ گام ۴ را ببینید). آن بازقالب‌بندی را جدا از اصلاح محتواها کامیت کنید.
- **ارقام بی‌خبر فارسی شده‌اند** — قانون `FA006` به‌صورت پیش‌فرض خاموش است؛ بررسی کنید در `.parslint.json` گزینه `convert_digits_to_persian` روی `true` نباشد.
