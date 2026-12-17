# DarkEngine · Dungeon Knight

[![CI](https://github.com/HillexOmavros/DarkEngine/actions/workflows/ci.yml/badge.svg)](https://github.com/HillexOmavros/DarkEngine/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20|%203.12%20|%203.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**DarkEngine** is a tiny 2D pixel-art platformer engine in pure Python on top of pygame — no image,
font or audio files anywhere in the repository: every sprite is drawn from text, the font is a
hand-made 5×7 bitmap, and every sound and music track is synthesised from numbers.

**Dungeon Knight** («Рыцарь подземелья») is the little game the engine was built for: descend three
floors of a dungeon, swing your sword, find the keys and defeat the Dungeon Lord.

![gameplay](docs/dungeon_knight.gif)

| Title | The catacombs | The Lord's lair |
| --- | --- | --- |
| ![title](docs/screenshot_title.png) | ![catacombs](docs/screenshot_catacombs.png) | ![lair](docs/screenshot_lair.png) |

The game speaks English and Russian and picks the language of your system on first launch.

## Run it

```bash
pip install -r requirements.txt   # pygame is the only dependency
python main.py                    # or: python -m game
```

| | |
| --- | --- |
| Arrows / WASD | move |
| Space, W, ↑, Z | jump (hold for a higher jump) |
| X, J, K | sword |
| ↓ + jump | drop through wooden platforms |
| Esc, P | pause |
| M / F11 | mute / fullscreen |

## What's in the engine

* **`Game`** — window with crisp integer scaling and a fixed-timestep (60 Hz) loop; the renderer
  interpolates positions between steps (`Body.draw_rect`, `Camera.begin(game.alpha)`), so motion
  stays equally smooth on 60, 120 and 144 Hz screens and physics are identical everywhere;
* **`Scene` / `SceneManager`** — a scene stack: titles, levels, pause overlays;
* **`TileMap`** — levels written as ASCII text with a legend of tiles and spawn markers;
* **`World` / `Body`** — AABB physics: sub-stepped movement, one-way platforms, moving solids that
  carry riders along, crush detection;
* **`Camera`** — smooth follow with a dead zone, world clamping and screen shake;
* **`pixel_art` / `Animation`** — sprites and animation frames from plain strings, with flipping,
  scaling and recolouring;
* **`draw_text` / `PixelFont`** — a 5×7 pixel font with Latin **and Cyrillic** glyphs and a shadow;
* **`Particles`** — dust, sparks, embers, blood;
* **`Audio`** — chiptune SFX and multi-track songs synthesised with the standard library only
  (square/saw/triangle/noise, decay, vibrato, WAV export);
* **`Menu`, `Storage`, `Input`** — menus with keyboard and mouse, JSON save files, action-based input.

A complete game in a dozen lines:

```python
from darkengine import Game, Scene, draw_text

class Hello(Scene):
    def draw(self, surface):
        surface.fill((24, 20, 37))
        draw_text(surface, "HELLO, DUNGEON", (160, 86), (255, 255, 255), align="center")

Game("Hello", size=(320, 180)).run(Hello)
```

## About the game

Three floors, each with its own palette, monsters and music: **the catacombs** (slimes), **the halls**
(skeletons, bats, a moving platform), and **the Lord's lair**. Braziers are checkpoints, keys open the
locked treasure vaults, coins and spared hearts are your score. The portcullis behind the Dungeon Lord
crumbles only when he does. The look is deliberately minimal: flat brick tiles with thin joints over a
sparse panel background, so the characters stay readable.

The repository also shows the practices around a small game project: **160 pytest tests** (engine
mechanics, level well-formedness, i18n completeness, the knight's moves, the whole scene flow) and a
GitHub Actions CI matrix (Ubuntu + Windows, Python 3.11–3.13).

```
darkengine/   the engine (physics, tilemaps, camera, particles, font, audio, UI, scenes)
game/         Dungeon Knight: assets, levels, entities, scenes, i18n, entry point
tests/        160 pytest tests for both
docs/         screenshots
main.py       python main.py starts the game
```

## Development

```bash
pip install pygame pytest
python -m pytest          # the full suite
```

## Лицензия и автор

Проект сделан **HillexOmavros (Egor)** как учебно-портфолиный. Лицензия — [MIT](LICENSE).

---

# DarkEngine · Рыцарь подземелья (по-русски)

**DarkEngine** — крошечный 2D-движок для пиксельных платформеров на чистом Python поверх pygame.
В репозитории нет ни одной картинки, шрифта или звука: спрайты рисуются текстом, шрифт — ручная
растровая сетка 5×7, а все звуки и музыка синтезируются из чисел.

**«Рыцарь подземелья»** — игра-пример на этом движке: три этажа подземелья, меч, ключи и бой с
Лордом подземелья.

![геймплей](docs/dungeon_knight.gif)

| Титул | Катакомбы | Логово лорда |
| --- | --- | --- |
| ![титул](docs/screenshot_title_ru.png) | ![катакомбы](docs/screenshot_catacombs.png) | ![логово](docs/screenshot_lord.png) |

Игра сама выбирает язык системы (русский или английский); язык можно переключить в меню.

## Запуск

```bash
pip install -r requirements.txt   # единственная зависимость — pygame
python main.py                    # или: python -m game
```

| | |
| --- | --- |
| Стрелки / WASD | бег |
| Пробел, W, ↑, Z | прыжок (чем дольше держишь, тем выше) |
| X, J, K | удар мечом |
| ↓ + прыжок | спрыгнуть с деревянной платформы вниз |
| Esc, P | пауза |
| M / F11 | звук / полный экран |

## Что умеет движок

* **`Game`** — окно с целочисленным масштабированием «пиксель в пиксель» и фиксированный шаг
  симуляции 60 Гц; рендер интерполирует положения между шагами (`Body.draw_rect`,
  `camera.begin(game.alpha)`), поэтому движение одинаково плавное на экранах с 60, 120 и 144 Гц,
  а физика — одинакова на любом компьютере;
* **`Scene` / `SceneManager`** — стек сцен: титулы, уровни, оверлеи паузы;
* **`TileMap`** — уровни пишутся ASCII-текстом с легендой тайлов и маркерами спавна;
* **`World` / `Body`** — AABB-физика: подшаговое движение, однонаправленные платформы, движущиеся
  опоры, которые переносят персонажа, определение раздавливания;
* **`Camera`** — плавное слежение с мёртвой зоной, ограничение картой, тряска экрана;
* **`pixel_art` / `Animation`** — спрайты и кадры анимации из строк: отражение, масштаб, перекраска;
* **`draw_text` / `PixelFont`** — шрифт 5×7 с латиницей **и кириллицей**, тень, выравнивание;
* **`Particles`** — пыль, искры, угольки, кровь;
* **`Audio`** — чиптюн-звуки и многодорожечная музыка только средствами стандартной библиотеки
  (square/saw/triangle/noise, затухание, вибрато, экспорт в WAV);
* **`Menu`, `Storage`, `Input`** — меню с клавиатурой и мышью, JSON-сохранения, ввод по действиям.

Мини-игра в десяток строк — в примере выше (раздел *What's in the engine*).

## Об игре

Три этажа со своей палитрой, монстрами и музыкой: **катакомбы** (слизни), **залы** (скелеты,
летучие мыши, движущаяся платформа) и **логово Лорда**. Жаровни — контрольные точки, ключи открывают
запертые сокровищницы, очки дают монеты и нетронутые сердца. Решётка за Лордом подземелья рассыпается
только вместе с ним. Стиль нарочно минималистичный: плоские кирпичи с тонкими швами и разреженный
панельный фон — персонажи читаются мгновенно.

Внутри — **160 pytest-тестов** (механика движка, целостность уровней, полнота локализации, приёмы
рыцаря, поток сцен целиком) и CI на GitHub Actions (Ubuntu + Windows, Python 3.11–3.13).

## Автор

Проект сделан **HillexOmavros (Egor)** как учебно-портфолиный. Лицензия — [MIT](LICENSE).
