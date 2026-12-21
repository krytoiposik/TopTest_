# TopTest

TopTest: учебный проект адаптивного веб-приложения с лентой публикаций. После входа пользователь сможет читать чужие записи и добавлять свои.

## Состояние бэкенда

Это рабочая ветка серверной части TopTest. Пока создана только структура проекта. Файлы пустые, сервер не запускается, PostgreSQL ещё не подключена.

- `app/main.py`: точка входа приложения и маршруты API.
- `app/database.py`: подключение к локальной PostgreSQL.
- `migrations/001_init.sql`: создание таблиц по ER-диаграмме.
- `requirements.txt`: зависимости бэкенда.

## План работы

1. Настроить локальную PostgreSQL и создать таблицы.
2. Реализовать регистрацию с проверкой уникальности логина и телефона, затем вход.
3. Реализовать создание публикации с необязательным фото, ленту и просмотр отдельного поста.
4. Проверить запросы через Swagger UI и убедиться, что данные сохраняются в базе.

## Дизайн


[Макеты в Figma](https://www.figma.com/design/nUwtf4UouU5nuyiQTDijyf) охватывают пять экранов. Для регистрации и входа отдельно показаны ошибки заполнения форм, занятые логин и телефон, неверный пароль.


Сценарии ошибок в прототипе · [Компьютер](https://www.figma.com/proto/nUwtf4UouU5nuyiQTDijyf?node-id=18-2277) · [Телефон](https://www.figma.com/proto/nUwtf4UouU5nuyiQTDijyf?node-id=18-4943)


## API и диаграммы последовательности


[Контракт API версии 0.1.0](openapi.yaml) описывает запросы, ответы и возможные ошибки. Файл можно открыть в Swagger Editor. Для отправки запросов понадобится сервер.


| Сценарий | Метод и путь | Диаграмма |
| --- | --- | --- |
| Регистрация | `POST /api/registration` | [PNG](docs/sequence/01-register.png) · [PlantUML](docs/sequence/01-register.puml) |
| Вход | `POST /api/login` | [PNG](docs/sequence/02-login.png) · [PlantUML](docs/sequence/02-login.puml) |
| Создание публикации | `POST /api/createPost` | [PNG](docs/sequence/03-create.png) · [PlantUML](docs/sequence/03-create.puml) |
| Лента | `GET /api/posts` | [PNG](docs/sequence/04-feed.png) · [PlantUML](docs/sequence/04-feed.puml) |
| Просмотр публикации | `GET /api/posts/{post_id}` | [PNG](docs/sequence/05-post.png) · [PlantUML](docs/sequence/05-post.puml) |


## Схема данных


[ER-диаграмма](docs/TopTest.png) показывает связи между пользователями, сеансами входа, публикациями и изображениями. [Исходник для draw.io](docs/TopTest.drawio)
