# Домашно 3

Агентът на Декстър работи, но е бавен - всеки tool чака предишния да приключи, а паметта му изчезва при всяко рестартиране. Освен това моделът вече не живее в лабораторията, а на отделен сървър. Декстър отново разчита на вас, за да направите агента по-бърз и по-умен.

## Модел през HTTP

Класът `LLM` вече не е нужен - махнете го от решението си. Моделът е HTTP сървър, а агентът приема неговия адрес:

```python
agent = Agent("http://localhost:8000", tool_registry, skills)
```

Новата сигнатура е `Agent(model_url: str, registry: ToolRegistry, skills: SkillManager)`.

В `run(user_message: str)` агентът форматира потребителското съобщение както в Домашно 2 и го изпраща с `POST` заявка към `{model_url}/chat`, като тялото на заявката е самото съобщение (JSON). Отговорът на сървъра е JSON списък със съобщения на модела, в същия формат като в Домашно 2. Агентът ги обработва едно по едно, по същите правила.

За HTTP заявката използвайте библиотеката `requests`.

Към домашното ви предоставяме `llm.py` - примерен сървър, с който да тествате. Стартира се с `python3 llm.py` и слуша на `http://localhost:8000`. Сървърът разпознава съобщенията `hello`, `skill`, `memory`, `tools`, `wait`, `files` и `time`. За всяко друго съобщение връща отговор по подразбиране.

## Паралелно изпълнение на tool-ове

Досега tool-овете в едно съобщение се изпълняваха един след друг. Вече всеки tool call от едно съобщение се изпълнява в отделна нишка (`threading.Thread`).

- Агентът изчаква всички tool-ове от съобщението да приключат, и чак тогава връща (`yield`) резултатите им и продължава със следващото съобщение от модела.
- Резултатите се връщат в реда, в който tool-овете са **приключили**, а не в реда, в който са извикани.
- Понеже tool-овете в едно съобщение се изпълняват едновременно, редът им не е гарантиран. Ако един tool зависи от резултата на друг (например `read_memory` след `write_memory`), моделът ще ги изпрати в отделни съобщения.
- Ако в tool call липсва `tool_name`, се използва празен низ, а ако липсват `arguments` - празен списък.

Форматът на резултатите (`"Tool result: ..."`, `"Memory written"`, `"Memory loaded: ..."`) и обработката на грешки остават както в Домашно 2.

## Клас `MemoryManager`

Паметта вече не е речник в агента, а се пази във файл, за да не се губи между стартиранията. За целта дефинирайте клас `MemoryManager`, който приема пътя до файла - `MemoryManager(path: str)`. Агентът създава своя `MemoryManager` с файл `"temp.md"`.

Всеки запис е на отделен ред, във формат `<key>@<value>`. Ключовете и стойностите никога няма да съдържат символа `@`.

Записването на вече съществуващ ключ го презаписва - ако един ключ се среща няколко пъти във файла, валидна е винаги **последната** му стойност (както при `read_key`, така и при `read`).

Класът има три метода:

- `write_key(key: str, value: str)` - добавя нов запис в края на файла.
- `read_key(key: str)` - връща стойността за дадения ключ, без символа за нов ред. Ако ключът липсва, или файлът все още не съществува, връща `"Memory not found"`.
- `read()` - връща речник с всички записи (отново без символа за нов ред). Ако файлът все още не съществува, връща празен речник.

Tool-овете `write_memory` и `read_memory` работят както в Домашно 2, но вече използват `MemoryManager`. Методът `read_memory()` на агента връща резултата от `read()`.

Понеже tool-овете се изпълняват в отделни нишки, `MemoryManager` трябва да е безопасен за използване от няколко нишки едновременно - достъпът до файла трябва да е защитен (например със `threading.Semaphore`).

## Клас `SkillManager`

Агентът вече може да зарежда умения (skills) - Markdown файлове с инструкции. Дефинирайте клас `SkillManager`, който приема директория - `SkillManager(skills_dir: str)`.

Класът има един метод:

- `read_skill(skill_name: str)` - връща съдържанието на файла `<skills_dir>/<skill_name>.md`. Ако файлът не може да бъде прочетен, връща `"Error when reading skill"`.

Както и `MemoryManager`, `SkillManager` трябва да е безопасен за използване от няколко нишки едновременно.

Добавяме нов tool `read_skill`, който приема името на умението като единствен аргумент. Той се обработва директно от агента (както `read_memory` и `write_memory`) - не е нужно да бъде регистриран, и има предимство пред tool със същото име в `ToolRegistry`. Агентът връща (`yield`) директно съдържанието на умението, без `"Tool result: "` отпред.

## Нови tool-ове

Освен `add`, `concat` и `ask_user`, добавете следните tool-ове:

- `read_file(file_path)` - връща съдържанието на файла. При грешка връща `"Error when reading file <file_path>"`.
- `write_file(file_path, content)` - записва `content` във файла (презаписва го, ако съществува). Връща `"Successfully wrote <file_path>"`, а при грешка - `"Error when writing file <file_path>"`.
- `wait(seconds)` - изчаква `seconds` секунди (може да е дробно число) и връща `"Waited <seconds>s"`, където `<seconds>` е подаденият низ.
- `list_files(path)` - връща имената на файловете и директориите в `path`, сортирани по азбучен ред и разделени със `", "`. При грешка връща `"Error when listing <path>"`.
- `current_time()` - не приема аргументи и връща текущото време във формат ISO 8601, с точност до секунди (например `"2026-11-30T23:39:46"`).

## Всичко останало

Всичко, което не е описано изрично тук, остава както в Домашно 2.

## Очаквана структура

При разархивиране на домашното, трябва да бъде получена следната структура:

```bash
agent.py
```

## Пример

```python
tool_registry = ToolRegistry()
tool_registry.register("add", add)
tool_registry.register("concat", concat)
tool_registry.register("write_file", write_file)
tool_registry.register("wait", wait)

agent = Agent("http://localhost:8000", tool_registry, SkillManager("skills"))

for message in ["memory", "tools", "wait"]:
    for result in agent.run(message):
        if isinstance(result, tuple):
            print(result[0])
            print(f"(Usage: {result[1]} tokens)")
        else:
            print(result, end=" ")
```

```bash
$ python3 llm.py &
$ python3 agent.py
Let me remember that. Memory written Memory loaded: Dexter Lab stop
(Usage: 14 tokens)
Running a few tools. Tool result: 9 Tool result: Dexter Tool result: Successfully wrote output.txt stop
(Usage: 16 tokens)
Waiting a bit. Tool result: Waited 1s Tool result: Waited 1s Tool result: Waited 1s stop
(Usage: 6 tokens)
```

Трите извиквания на `wait` се изпълняват паралелно, затова последният отговор отнема около 1 секунда, а не 3. Редът на резултатите при `tools` може да е различен.
