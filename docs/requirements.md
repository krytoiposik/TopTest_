# TopTest. Требования для разработки

Исходный документ — «топ_колледж_практика_1(3).docx». Действия пользователя и ответы сервера проверяются в [браузере](../scripts/blog_e2e.py) и [через API](../tests/test_api.py).

| Задача | Экран и действие | Передача данных и результат |
|---|---|---|
| [TOP-38](https://osamason.atlassian.net/browse/TOP-38) | Регистрация на /registration | Отправить multipart на POST /api/registration. Поля firstName, lastName, username от 3 до 20 символов, phone со знаком + и 11 цифрами, birthDay в ISO, возраст 18–100, password длиной 8–12 с обоими регистрами латиницы, цифрой и спецсимволом. Аватар необязателен. Показать все ошибки в соответствующих полях. После успеха показать ключ только на экране подтверждения. |
| [TOP-45](https://osamason.atlassian.net/browse/TOP-45) | Вход на /login | Проверять поля после нажатия. При неверном формате не обращаться к серверу. POST /api/login принимает JSON с username и password. Для 401 предложить проверить логин и пароль. Токен передавать в X-Auth-Token. |
| [TOP-46](https://osamason.atlassian.net/browse/TOP-46) | Кнопка «+» и редактор | POST /api/createPost принимает title, description и content до 40, 100 и 1000 символов. Необязательный image — PNG, JPG или JPEG до 2 МБ. После записи открыть /posts/{id}. Автор может изменить или удалить свой пост. |
| [TOP-47](https://osamason.atlassian.net/browse/TOP-47) | Блог на /blog | GET /api/posts общедоступен. Сортировать по createdAt от новых к старым. Для пустого массива показать приглашение к публикации. На ПК две колонки, на телефоне одна по умолчанию и переключатель на две. |
| [TOP-48](https://osamason.atlassian.net/browse/TOP-48) | Карточка или /posts/{id} | GET /api/posts/{id} требует токен. Показать дату, title, content и mainImage.cdnUrl либо заглушку. При 403 из-за недействительного токена предложить вход, при 404 сообщить об отсутствии записи. |

[Спецификация](../openapi.yaml) · [Схема данных](TopTest.drawio) · [Регистрация и публикации](../frontend/app.js)
