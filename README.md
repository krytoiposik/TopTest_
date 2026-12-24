# TopTest

Учебный блог на FastAPI и PostgreSQL. Сайт и API запускаются вместе.

## Запуск в настроенном Codespaces

В терминале Bash из корня проекта выполните

```bash
source .venv312/bin/activate
python run.py --demo
```

Во вкладке Ports откройте порт 8010. Корневой адрес откроет сайт `/ui/`. Документация API доступна по пути `/docs`. Для входа в новой демобазе нажмите «Войти» и используйте `anna01` и `Demo123!`. Для остановки нажмите Ctrl+C. Для команд Git откройте отдельный терминал.

## E2E блога в Chromium

В активированном окружении Python 3.12 выполните из корня проекта

```bash
python -m pip install -r requirements-test.txt
python -m playwright install chromium --only-shell
python -m scripts.blog_e2e
```

Если в Linux отсутствуют системные библиотеки Chromium, выполните `python -m playwright install --with-deps chromium --only-shell` с правами на установку пакетов.

Тест самостоятельно запускает сервер и временную PostgreSQL на свободных портах. Браузер проходит регистрацию (включая имена с ё/Ё и показ пароля), автоматический вход, выход, проверку неверного пароля и повторный вход. Затем он публикует запись с изображением, обновляет блог и открывает запись из списка. Затем проверяет масштаб 1:1, редактирование, удаление фотографии и самой записи. Ожидаются строки PASS для 1440×900 и 375×812. После проверки временная база и файлы удаляются.

## Материалы практики

[Отчёт и дневник](docs/practice.md) · [Проверки и дефекты](docs/qa.md) · [Результаты](docs/test-results.txt) · [Задачи Jira](https://osamason.atlassian.net/jira/software/projects/TOP/boards/2) · [Требования для разработки](docs/requirements.md)

Отдельно можно открыть `/registration`, `/login`, `/blog` и `/posts/{id}`. Сразу после регистрации компактное уведомление с кнопкой-ключом исчезает через 15 секунд. Если открыть ключ, введённые данные доступны 15 секунд после открытия, затем уведомление и данные исчезают. Крестик, Escape и переход на другую страницу закрывают их сразу. Используйте вымышленные данные. На телефоне переключатель меняет количество колонок блога.

## Запуск в Windows

Установите Python 3.12 x64 с командой `py` или `python`. Для первой установки зависимостей нужен интернет. В PowerShell выполните

```powershell
git clone --branch develope https://github.com/krytoiposik/TopTest_.git
cd TopTest_
.\start.cmd
```

Если проект уже скачан, запустите `start.cmd` из его корня. Скрипт создаёт виртуальное окружение и устанавливает зависимости из `requirements.txt`. Команда `.\.venv\Scripts\python.exe run.py` запускает сервер повторно без установки.

После сообщения `Application startup complete` откройте [сайт](http://127.0.0.1:8000/) или [Swagger UI](http://localhost:8000/docs). Проверить связь с базой можно в [health](http://localhost:8000/health). Для остановки нажмите Ctrl+C в терминале.

## PostgreSQL 16

1. Для показа запустите `demo.cmd` и дождитесь `Application startup complete`. Оставьте окно открытым. При первом запуске создаётся отдельная база в `.local/showcase` с двумя пользователями и тремя публикациями.
2. Запустите `psql.cmd` из той же папки. Штатный клиент PostgreSQL выполнит [запросы](docs/show.sql) и откроет консоль. Команда `\dt` выводит таблицы, `\d posts` показывает поля и связи, `\q` завершает сеанс.
3. Откройте [Swagger UI демо](http://127.0.0.1:8010/docs), войдите как `anna01` с учебным паролем `Demo123!`. После создания публикации выполните в psql `SELECT id, title, author_id FROM posts ORDER BY id DESC;`.

Для подключения в pgAdmin используйте Register → Server. Введите произвольное имя, адрес `127.0.0.1`, базу и пользователя `toptest`. Порт демо — 55433, пароль находится в локальном файле `.local/showcase/app.pass`. Для основной базы после запуска `start.cmd` порт 55432, файл `.local/app.pass`. Не передавайте эти файлы. Таблицы находятся в Databases → toptest → Schemas → public → Tables. Нажмите правой кнопкой на posts и выберите View/Edit Data → All Rows.

В TOP-27 приложен `TopTest-Demo.backup` в формате Custom. Для отдельной проверки создайте пустую базу UTF-8 в PostgreSQL 16 и выберите Restore с параметрами No owner и No privileges. Копия содержит учебные строки, без активных сеансов. Фотографии хранятся вне базы. Для демонстрации фото через API используйте demo.cmd.

[SQL-дамп](docs/TopTest-PostgreSQL.sql) содержит структуру таблиц и отметку о первой миграции. Для обычного запуска импорт не требуется. Чтобы проверить файл отдельно, создайте пустую базу UTF-8 и выполните `psql -X -v ON_ERROR_STOP=1 -d toptest -f docs/TopTest-PostgreSQL.sql` с параметрами своего сервера.

## Проверка через Swagger UI

Раскройте метод, нажмите **Try it out**, заполните поля и нажмите **Execute**.

1. Зарегистрируйтесь через `POST /api/registration`. Для первого запуска подойдут готовые значения. При повторной регистрации меняйте логин и телефон. Дубли возвращают HTTP 400 с кодами `2` и `4` соответственно.
2. В `POST /api/login` отправьте JSON с теми же данными, например `{"username":"demo123","password":"Demo123!"}`. Скопируйте значение `token` без кавычек.
3. Вверху нажмите **Authorize**, вставьте токен без префикса Bearer, нажмите **Authorize** и **Close**. Swagger добавляет заголовок `X-Auth-Token`. Сеанс действует 24 часа.
4. Создайте запись через `POST /api/createPost`. Заголовок, описание и текст обязательны, пределы составляют 40, 100 и 1000 символов. Фото JPG, JPEG или PNG до 2 МиБ можно пропустить. Сохраните `item.id`.
5. Откройте ленту через `GET /api/posts`. Лента доступна гостю, новые записи идут первыми. Передайте сохранённый ID в `GET /api/posts/{post_id}` с токеном.
6. Для **PATCH** отправьте только изменяемые поля. Снимите **Send empty value** у пропущенных текстовых полей. Для удаления фото выберите `removeImage=true`. **DELETE** удаляет запись и возвращает 204. Чужие записи защищены от изменения и удаления (403). После удаления запрос по ID вернёт 404.

## Хранение данных

По умолчанию `run.py` запускает PostgreSQL из пакета pgserver на 127.0.0.1:55432, создаёт базу `toptest` и применяет [миграции](migrations/). Таблица `schema_migrations` отслеживает версии. Данные, сгенерированные пароли базы, журнал и загрузки хранятся в `.local/` и остаются после остановки. Не публикуйте эту папку и файл `.env`. В таблицах пользователей и сессий сохраняются хеши паролей и токенов.

Для другого порта скопируйте [.env.example](.env.example) в `.env` и измените `PORT` или `PG_LOCAL_PORT`. Переменная `PG_BIN` задаёт каталог с программами PostgreSQL, `DATA_DIR` задаёт каталог данных. Если указать `DATABASE_URL` для собственной пустой базы PostgreSQL с правами создания таблиц, встроенный сервер не запускается. Оба режима рассчитаны на локальную разработку.

## Автоматические проверки

После установки основных зависимостей откройте второй терминал в каталоге проекта. Команда unittest создаёт временную PostgreSQL со своим портом, независимо от рабочей базы.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m coverage run -m unittest discover -v
.\.venv\Scripts\python.exe -m coverage report
```

Набор из 33 тестов проверяет валидацию, вход, права автора, границы размеров файлов, работу PostgreSQL и соответствие примеров ответов схемам OpenAPI. [Отчёт о покрытии](docs/coverage.txt) учитывает строки и ветвления модулей `app`. Порог проверки составляет 80%.

### Только изолированные юнит-тесты

В активированном окружении выполните команды ниже. Отдельный файл данных сохраняет [покрытие пяти ключевых модулей](docs/unit-coverage.txt) независимо от общего прогона.

```bash
python -m coverage run --data-file=.coverage-unit -m unittest tests.test_services tests.test_validation
python -m coverage report --data-file=.coverage-unit --include="app/validation.py,app/auth.py,app/registration.py,app/posts.py,app/feed.py" -m
```

### Проверка Swagger UI

Для сквозной проверки через Swagger UI нужен работающий сервер и установленный Chrome. Можно выбрать Edge параметром `--browser msedge`. Сценарий создаёт тестовый аккаунт и сеанс, загружает фото, проверяет ленту и просмотр, редактирует и удаляет свой пост. Аккаунт остаётся в базе. Для отдельной демонстрационной базы перед запуском сервера задайте в PowerShell `$env:DATA_DIR=".local/demo"` при пустом `DATABASE_URL`.

```powershell
.\.venv\Scripts\python.exe scripts/swagger_e2e.py --port 8000
```

## Дизайн

[Макеты в Figma](https://www.figma.com/design/nUwtf4UouU5nuyiQTDijyf) охватывают пять экранов. Для регистрации и входа отдельно показаны ошибки заполнения форм, занятые логин и телефон, неверный пароль.

Сценарии ошибок в прототипе · [Компьютер](https://www.figma.com/proto/nUwtf4UouU5nuyiQTDijyf?node-id=18-2277) · [Телефон](https://www.figma.com/proto/nUwtf4UouU5nuyiQTDijyf?node-id=18-4943)

## API и диаграммы последовательности

[Контракт API 0.2.0](openapi.yaml) описывает семь операций. Для отправки запросов используйте [локальный Swagger UI](http://localhost:8000/docs). Для пяти основных сценариев доступны диаграммы последовательности.

По ТЗ после регистрации иконка ключа на клиенте показывает логин и пароль из текущей формы. После ухода с экрана клиент очищает эти данные. У сервера нет метода для получения пароля.

| Сценарий | Метод и путь | Диаграмма или доступ |
| --- | --- | --- |
| Регистрация | `POST /api/registration` | [PNG](docs/sequence/01-register.png) · [PlantUML](docs/sequence/01-register.puml) |
| Вход | `POST /api/login` | [PNG](docs/sequence/02-login.png) · [PlantUML](docs/sequence/02-login.puml) |
| Создание публикации | `POST /api/createPost` | [PNG](docs/sequence/03-create.png) · [PlantUML](docs/sequence/03-create.puml) |
| Лента | `GET /api/posts` | [PNG](docs/sequence/04-feed.png) · [PlantUML](docs/sequence/04-feed.puml) |
| Просмотр публикации | `GET /api/posts/{post_id}` | [PNG](docs/sequence/05-post.png) · [PlantUML](docs/sequence/05-post.puml) |
| Изменение своей публикации | `PATCH /api/posts/{post_id}` | Только автор |
| Удаление своей публикации | `DELETE /api/posts/{post_id}` | Только автор |

## Схема данных

[ER-диаграмма](docs/TopTest.png) показывает связи между пользователями, сеансами входа, публикациями и изображениями. [Исходник для draw.io](docs/TopTest.drawio)


## Allure: отчёт по автоматическим проверкам

В активированном окружении Python 3.12 выполните из корня проекта:

```bash
python -m pip install -r requirements-allure.txt
python -m playwright install chromium --only-shell
python -m pytest -q tests qa/allure_browser.py --alluredir=allure-results --clean-alluredir --allure-no-capture
```

Команда запускает 33 проверки API, сервисов и валидации, а также три сценария Chromium: блог на экранах 1440×900 и 375×812 и работа со Swagger UI. Базы временные, рабочий аккаунт и запущенный сервер не нужны. Мобильный размер окна не заменяет проверку на физическом телефоне.

Чтобы собрать автономный HTML, нужны Java и Allure CLI 2.34.1. Если на компьютере уже есть Java и npm, установку CLI можно заменить командой:

```bash
npx --yes --package allure-commandline@2.34.1 allure generate allure-results --clean --single-file -o allure-report
```

При установленном CLI выполните `allure generate allure-results --clean --single-file -o allure-report`. Откройте `allure-report/index.html` в браузере. Для просмотра готового файла не нужны Python, Java, интернет или сервер.
