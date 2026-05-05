@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed --name WordlistQuiz quiz_words.py
echo.
echo Готово: dist\WordlistQuiz.exe
echo Положи рядом с exe файл wordlist.csv (или .docx/.pdf) или выбирай путь в приложении.
echo Для PDF перед сборкой: pip install -r requirements.txt (нужен pdfplumber).
echo Для веб-страницы (один JS без vendor): python tools\embed_web_libs.py
pause
