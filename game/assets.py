"""Every picture and sound of Dungeon Knight, generated at start-up.

Sprites are pixel art written as text (one character per pixel), the dungeon
tiles are drawn with a few rectangles and tinted per floor, and all audio is
synthesised from numbers. There are no asset files to load.
"""

from __future__ import annotations

import pygame

from darkengine import (
    Audio,
    Song,
    Tile,
    Track,
    delay,
    flip,
    mix,
    noise,
    normalize,
    pixel_art,
    pixel_art_frames,
    render_song,
    scale,
    tone,
)

from . import settings

PALETTE = {
    "k": (18, 16, 28),       # outline
    "s": (205, 212, 226),    # steel, lit
    "S": (126, 134, 158),    # steel, shadow
    "r": (226, 64, 64),      # red
    "R": (150, 34, 44),      # dark red
    "g": (250, 204, 70),     # gold
    "G": (176, 128, 36),     # gold, shadow
    "w": (236, 234, 222),    # bone
    "W": (168, 164, 150),    # bone, shadow
    "n": (96, 204, 104),     # slime
    "N": (44, 128, 66),      # slime, shadow
    "p": (132, 92, 176),     # bat wing
    "P": (76, 48, 112),      # bat body
    "o": (255, 164, 48),     # flame
    "y": (255, 236, 120),    # flame, hot
    "c": (92, 212, 224),     # magic glow
    "b": (128, 84, 52),      # wood
    "B": (84, 54, 36),       # wood, shadow
    "m": (118, 122, 140),    # stone
    "e": (255, 255, 255),    # white
}

CLEAR = (0, 0, 0, 0)

#: Colours of the three floors, from the entrance down to the lair.
THEMES = [
    dict(bg=(20, 19, 32), back=(44, 42, 62), mortar=(26, 25, 40), brick=(104, 106, 128),
         hi=(150, 152, 172), name="catacombs"),
    dict(bg=(16, 24, 25), back=(36, 52, 48), mortar=(20, 28, 28), brick=(90, 112, 100),
         hi=(138, 160, 140), name="halls"),
    dict(bg=(28, 14, 24), back=(58, 30, 48), mortar=(32, 16, 28), brick=(118, 78, 100),
         hi=(166, 116, 140), name="lair"),
]


def _art(rows: list[str]) -> pygame.Surface:
    return pixel_art(rows, PALETTE)


def _shift(rows: list[str], n: int) -> list[str]:
    """Move art ``n`` pixels to the right."""
    return ["." * n + row[: len(row) - n] for row in rows]


def _tint(color: tuple[int, int, int], amount: int) -> tuple[int, int, int]:
    return tuple(max(0, min(255, channel + amount)) for channel in color)


def _rect(surface: pygame.Surface, color, x: int, y: int, w: int, h: int) -> None:
    pygame.draw.rect(surface, color, (x, y, w, h))


# --------------------------------------------------------------------- knight

KNIGHT_TOP = [
    "......rrr.......",
    ".....rrrr.......",
    "....kkkkkk......",
    "..kssssssk......",
    "..kskkkksk......",
    "..kssssssk......",
    "...kssssk.......",
    "..kksssskk......",
    "..kSkssssSk.....",
    "..kSkssssSk.....",
    "...kksssskk.....",
    "....kssssk......",
]
LEGS_IDLE = ["....kSkkSk......", "....kSkkSk......", "...kkk..kkk....."]
LEGS_RUN_A = ["....kSkkSk......", "...kSk..kSk.....", "..kkk....kkk...."]
LEGS_RUN_B = ["....kSkkSk......", ".....kSSk.......", ".....kkkk......."]
LEGS_RUN_C = ["....kSkSSk......", "....kSk..kSk....", "....kkk...kkk..."]
LEGS_JUMP = ["....kSkkSk......", "...kSSkkSSk.....", "...kkk..kkk....."]

SLASH_HIGH = [
    "...........kk...",
    "..........kwwk..",
    "..........kwwk..",
    ".........kwwk...",
    ".........kwwk...",
    "........kwwk....",
    "........kwwk....",
    ".......kwwk.....",
    ".......kwwk.....",
    "......kkkk......",
    "......kbbk......",
] + ["................"] * 5
SLASH_MID = ["................"] * 7 + [
    ".....kkkkkkkkkk.",
    "....kwwwwwwwwwwk",
    ".....kkkkkkkkkk.",
] + ["................"] * 6
SLASH_LOW = ["................"] * 5 + [
    "......kkkk......",
    "......kbbk......",
    ".......kwwk.....",
    ".......kwwk.....",
    "........kwwk....",
    "........kwwk....",
    ".........kwwk...",
    ".........kwwk...",
    "..........kwwk..",
    "..........kwwk..",
    "...........kk...",
]

# ------------------------------------------------------------------- monsters

SLIME_BIG = [
    "................", "................", "................", "................",
    "................", "................", "................", "................",
    "....kkkkkk......",
    "...knnnnnnk.....",
    "..knnknnknnk....",
    "..knnnnnnnnk....",
    ".knnnnnnnnnnk...",
    ".knNnnnnnnNnk...",
    ".kNNNNNNNNNNk...",
    "..kkkkkkkkkk....",
]
SLIME_FLAT = ["................"] * 10 + [
    "...kkkkkkkk.....",
    "..knnknnknnk....",
    ".knnnnnnnnnnk...",
    ".knNnnnnnnNnk...",
    "kNNNNNNNNNNNNk..",
    ".kkkkkkkkkkkk...",
]

SKELETON_TOP = [
    "................",
    "....kkkkk.......",
    "...kwwwwwk......",
    "...kwkwkwk......",
    "...kwwwwwk......",
    "....kwwwk.......",
    "...kkwkwkk......",
    "..kwwwwwwwk.....",
    "..kwkwkwkwk.....",
    "..kwkwkwkwk.....",
    "...kwkwkwk......",
    "....kkkkk.......",
]
SKELETON_LEGS_A = ["....kw.kwk......", "....kw.kwk......", "....kw.kwk......", "...kkk.kkk......"]
SKELETON_LEGS_B = ["....kw.kwk......", "...kw...kwk.....", "...kw...kw......", "..kkk...kkk....."]

BAT_UP = ["................"] * 4 + [
    "..kk........kk..",
    ".kppk......kppk.",
    ".kpppk....kpppk.",
    ".kppppkkkkppppk.",
    "..kpppPPPPpppk..",
    "...kpRPPPPRpk...",
    "....kPPPPPPk....",
    ".....kkkkkk.....",
] + ["................"] * 4
BAT_DOWN = ["................"] * 6 + [
    "....kkkkkkkk....",
    "..kkpPPPPPPpkk..",
    ".kpppRPPPPRpppk.",
    ".kppkPPPPPPkppk.",
    ".kpk.kkkkkk.kpk.",
    "..k..........k..",
] + ["................"] * 4

# ---------------------------------------------------------------------- items

HEART = ["................"] * 5 + [
    "....RR..RR......",
    "...RRRRRRRR.....",
    "...RrRRRRRR.....",
    "....RRRRRR......",
    ".....RRRR.......",
    "......RR........",
] + ["................"] * 5

KEY = ["................"] * 5 + [
    "..kkk...........",
    ".kgggk..........",
    ".kgggkkkkkkkkkk.",
    ".kgggkggggggggk.",
    ".kgggkkkkkkggkk.",
    "..kkk.....kk.kk.",
] + ["................"] * 5

TORCH_FLAMES = [
    [
        "................", "................",
        ".......o........",
        "......oo........",
        "......oy........",
        ".....oyyo.......",
        ".....oyoo.......",
    ],
    [
        "................", "................",
        "........o.......",
        ".......o........",
        "......yo........",
        ".....ooyo.......",
        ".....ooyy.......",
    ],
    [
        "................", "................",
        ".......y........",
        "......oy........",
        "......oo........",
        ".....oooo.......",
        ".....yyoo.......",
    ],
]
TORCH_STICK = [
    ".......bb.......",
    ".......Bb.......",
    ".......bb.......",
    ".......Bb.......",
    ".......bb.......",
    ".......Bb.......",
    "......bbbb......",
    "......kbbk......",
    ".......kk.......",
]

DOOR = [
    ".kkkkkkkkkkkkkk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kBBkkkkkkkkBBk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kBBkkkkkkkkBBk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kbbbbbkkbbbbbk.",
    ".kbbbbkggkbbbbk.",
    ".kbbbbkggkbbbbk.",
    ".kbbbbkkkkbbbbk.",
    ".kbbbbkbbkbbbbk.",
    ".kbbbbkbbkbbbbk.",
    ".kbbbbkbbkbbbbk.",
    ".kbbbbbkkbbbbbk.",
    ".kbbbbbbbbbbbbk.",
    ".kBBkkkkkkkkBBk.",
] + [".kbbbbbbbbbbbbk."] * 9 + [".kkkkkkkkkkkkkk."]


class Assets:
    """Builds and holds every image, animation, tile set and sound."""

    def __init__(self, audio: Audio | None) -> None:
        self.audio = audio
        self._tile_cache: dict[int, dict[str, Tile]] = {}
        self._build_sprites()
        self._build_sounds(audio.sample_rate if audio else 22050)

    # --------------------------------------------------------------- sprites

    def _build_sprites(self) -> None:
        def knight(legs: list[str]) -> pygame.Surface:
            return _art(KNIGHT_TOP + legs)

        self.knight_idle = knight(LEGS_IDLE)
        self.knight_run = [knight(LEGS_RUN_A), knight(LEGS_RUN_B), knight(LEGS_RUN_C)]
        self.knight_jump = knight(LEGS_JUMP)
        self.slash = [_art(SLASH_HIGH), _art(SLASH_MID), _art(SLASH_LOW)]

        self.slime = [_art(SLIME_BIG), _art(SLIME_FLAT)]
        skeleton = [
            _art(_shift(SKELETON_TOP + SKELETON_LEGS_A, 2)),
            _art(_shift(SKELETON_TOP + SKELETON_LEGS_B, 2)),
        ]
        self.skeleton = skeleton
        self.bat = [_art(BAT_UP), _art(BAT_DOWN)]
        self.lord = [self._make_lord(frame) for frame in skeleton]

        self.coin = self._coin_frames()
        self.heart = _art(HEART)
        mask = pygame.mask.from_surface(self.heart)
        self.heart_empty = mask.to_surface(setcolor=(84, 54, 58, 210), unsetcolor=(0, 0, 0, 0))
        self.key = _art(KEY)
        self.torch = [_art(flame + TORCH_STICK) for flame in TORCH_FLAMES]
        self.door = _art(DOOR)
        self.exit = [self._exit(False, 0), self._exit(True, 0), self._exit(True, 1)]
        self.checkpoint = [self._checkpoint(False, 0), self._checkpoint(True, 0), self._checkpoint(True, 1)]
        self.crumble = _brick(THEMES[0]["brick"], THEMES[0]["hi"], THEMES[0]["mortar"], cracked=True)
        self.slab = self._slab(THEMES[0]["brick"], THEMES[0]["hi"], THEMES[0]["mortar"])

        # white silhouettes for the hurt flash
        self.white: dict[int, pygame.Surface] = {}
        for image in [self.knight_idle, self.knight_jump, *self.knight_run, *self.slime, *self.skeleton,
                      *self.bat, *self.lord]:
            mask = pygame.mask.from_surface(image)
            self.white[id(image)] = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))

        # flipped copies (all art above faces right)
        self.flipped: dict[int, pygame.Surface] = {}
        for image in [self.knight_idle, self.knight_jump, *self.knight_run, *self.slash, *self.slime,
                      *self.skeleton, *self.bat, *self.lord]:
            self.flipped[id(image)] = flip(image, horizontal=True)
            if id(image) in self.white:
                self.flipped[id(self.white[id(image)])] = flip(self.white[id(image)], horizontal=True)

    def view(self, image: pygame.Surface, facing: int, flash: bool = False) -> pygame.Surface:
        """The image for a facing direction (1 = right), optionally as a white flash."""
        if flash:
            image = self.white[id(image)]
        return image if facing >= 0 else self.flipped[id(image)]

    def _make_lord(self, skeleton: pygame.Surface) -> pygame.Surface:
        lord = scale(skeleton, 2)
        for x in (14, 15, 18, 19):  # the eye sockets of the doubled skeleton
            for y in (6, 7):
                if lord.get_at((x, y)).a:
                    lord.set_at((x, y), PALETTE["r"])
        _rect(lord, PALETTE["k"], 9, 2, 16, 1)
        _rect(lord, PALETTE["g"], 10, 3, 14, 3)
        for x in (10, 13, 16, 19, 22):
            _rect(lord, PALETTE["k"], x, 0, 2, 1)
            _rect(lord, PALETTE["g"], x, 1, 2, 2)
        lord.set_at((16, 4), PALETTE["R"])
        return lord

    def _coin_frames(self) -> list[pygame.Surface]:
        gold, dark, hi = PALETTE["g"], PALETTE["G"], PALETTE["e"]
        frames = []
        for width in (6, 4, 2, 4):
            coin = pygame.Surface((16, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(coin, dark, (8 - width // 2 - 1, 4, width + 2, 9))
            pygame.draw.ellipse(coin, gold, (8 - width // 2, 5, width, 7))
            if width >= 4:
                _rect(coin, hi, 8 - width // 2 + 1, 6, 1, 2)
            frames.append(coin)
        return frames

    def _exit(self, open_: bool, frame: int) -> pygame.Surface:
        stone, dark, glow = PALETTE["S"], PALETTE["k"], PALETTE["c"]
        door = pygame.Surface((16, 32), pygame.SRCALPHA)
        _rect(door, stone, 1, 2, 14, 30)
        _rect(door, stone, 3, 0, 10, 2)
        _rect(door, dark, 3, 4, 10, 28)
        _rect(door, dark, 5, 2, 6, 2)
        if open_:
            _rect(door, glow, 4, 5, 8, 26)
            _rect(door, PALETTE["e"], 5 + 4 * frame, 9, 2, 2)
            _rect(door, PALETTE["e"], 9 - 4 * frame, 21, 2, 2)
        else:
            for x in (4, 8, 11):
                _rect(door, PALETTE["B"], x, 5, 2, 26)
        return door

    def _checkpoint(self, lit: bool, frame: int) -> pygame.Surface:
        stone, dark, gold = PALETTE["m"], PALETTE["k"], PALETTE["G"]
        shrine = pygame.Surface((16, 32), pygame.SRCALPHA)
        _rect(shrine, dark, 4, 18, 8, 14)
        _rect(shrine, stone, 5, 19, 6, 13)
        _rect(shrine, dark, 2, 30, 12, 2)
        _rect(shrine, dark, 2, 12, 12, 7)
        _rect(shrine, gold, 3, 13, 10, 2)
        _rect(shrine, dark, 4, 15, 8, 3)
        if lit:
            colors = (PALETTE["o"], PALETTE["y"]) if frame == 0 else (PALETTE["y"], PALETTE["o"])
            _rect(shrine, colors[0], 5, 6, 6, 6)
            _rect(shrine, colors[1], 6, 4, 4, 5)
            _rect(shrine, PALETTE["e"], 7, 6, 2, 2)
        return shrine

    @staticmethod
    def _slab(brick, hi, mortar) -> pygame.Surface:
        slab = pygame.Surface((48, 8), pygame.SRCALPHA)
        _rect(slab, hi, 0, 0, 48, 1)
        _rect(slab, brick, 0, 1, 48, 4)
        _rect(slab, mortar, 0, 5, 48, 1)
        _rect(slab, _tint(brick, -20), 0, 6, 48, 2)
        for x in (4, 24, 43):
            _rect(slab, mortar, x, 2, 2, 2)
        return slab

    # ----------------------------------------------------------------- tiles

    def tiles(self, theme_index: int) -> dict[str, Tile]:
        """The tile legend for a floor: bricks, ledges, spikes, torches, decor."""
        if theme_index in self._tile_cache:
            return self._tile_cache[theme_index]
        theme = THEMES[theme_index]
        brick, hi, mortar = theme["brick"], theme["hi"], theme["mortar"]
        steel, shadow = PALETTE["S"], PALETTE["k"]
        chain = pygame.Surface((16, 16), pygame.SRCALPHA)
        for y in range(0, 16, 6):
            _rect(chain, steel, 6, y, 4, 1)
            _rect(chain, steel, 6, y, 1, 5)
            _rect(chain, steel, 9, y, 1, 5)
        banner = pygame.Surface((16, 16), pygame.SRCALPHA)
        _rect(banner, shadow, 3, 0, 10, 1)
        _rect(banner, PALETTE["R"], 4, 1, 8, 12)
        pygame.draw.polygon(banner, CLEAR, [(4, 13), (7, 13), (5, 9)])
        pygame.draw.polygon(banner, CLEAR, [(12, 13), (9, 13), (11, 9)])
        _rect(banner, PALETTE["g"], 4, 2, 8, 1)
        _rect(banner, PALETTE["g"], 7, 5, 2, 2)
        bones = pygame.Surface((16, 16), pygame.SRCALPHA)
        _rect(bones, PALETTE["w"], 3, 10, 7, 1)
        _rect(bones, PALETTE["w"], 2, 9, 1, 1)
        _rect(bones, PALETTE["w"], 2, 11, 1, 1)
        _rect(bones, PALETTE["w"], 10, 9, 1, 1)
        _rect(bones, PALETTE["w"], 10, 11, 1, 1)
        _rect(bones, PALETTE["W"], 11, 12, 3, 2)
        _rect(bones, PALETTE["k"], 12, 12, 1, 1)

        spikes = pygame.Surface((16, 16), pygame.SRCALPHA)
        for x in range(0, 16, 4):
            pygame.draw.polygon(spikes, shadow, [(x, 15), (x + 4, 15), (x + 2, 7)])
            pygame.draw.polygon(spikes, steel, [(x + 1, 15), (x + 3, 15), (x + 2, 9)])
        _rect(spikes, shadow, 0, 15, 16, 1)

        gate = pygame.Surface((16, 16))
        gate.fill(shadow)
        for x in range(1, 16, 4):
            _rect(gate, steel, x, 0, 2, 16)
        _rect(gate, steel, 0, 3, 16, 1)
        _rect(gate, steel, 0, 11, 16, 1)

        half = settings.TILE
        tiles = {
            "#": Tile("brick", solid=True, frames=(_brick(brick, hi, mortar),)),
            "=": Tile("ledge", one_way=True, frames=(_ledge(brick, hi, mortar),)),
            "^": Tile("spikes", hazard=(2, 9, 12, 7), frames=(spikes,)),
            "*": Tile("torch", frames=tuple(self.torch), fps=7.0),
            "c": Tile("chain", frames=(chain,)),
            "n": Tile("banner", frames=(banner,)),
            "b": Tile("bones", frames=(bones,)),
            "G": Tile("gate", solid=True, frames=(gate,)),
            "D": Tile("door_bottom", solid=True, frames=(self.door.subsurface((0, half, 16, half)).copy(),)),
            "d": Tile("door_top", solid=True, frames=(self.door.subsurface((0, 0, 16, half)).copy(),)),
        }
        self._tile_cache[theme_index] = tiles
        return tiles

    def brick_top(self, theme_index: int) -> Tile:
        theme = THEMES[theme_index]
        return Tile("brick_top", solid=True, frames=(_brick(theme["brick"], theme["hi"], theme["mortar"], top=True),))

    def back_wall(self, theme_index: int) -> pygame.Surface:
        theme = THEMES[theme_index]
        return _back_wall(theme["back"], theme["mortar"])

    # ----------------------------------------------------------------- audio

    def _build_sounds(self, rate: int) -> None:
        sounds = {
            "jump": tone(330, 0.12, end_frequency=660, duty=0.25, volume=0.32, decay=0.1, sample_rate=rate),
            "land": noise(0.05, clock=2500, volume=0.18, decay=0.02, sample_rate=rate),
            "coin": mix(
                tone(988, 0.07, duty=0.5, volume=0.22, sample_rate=rate),
                delay(tone(1319, 0.28, duty=0.5, volume=0.22, decay=0.1, sample_rate=rate), 0.07, rate),
            ),
            "sword": mix(
                noise(0.12, clock=14000, volume=0.2, decay=0.03, seed=9, sample_rate=rate),
                tone(700, 0.1, end_frequency=250, wave="saw", volume=0.1, decay=0.04, sample_rate=rate),
            ),
            "hit": mix(
                noise(0.15, clock=5000, volume=0.3, decay=0.04, seed=4, sample_rate=rate),
                tone(220, 0.14, end_frequency=90, duty=0.5, volume=0.25, decay=0.05, sample_rate=rate),
            ),
            "hurt": mix(
                tone(300, 0.25, end_frequency=110, wave="saw", volume=0.26, decay=0.1, sample_rate=rate),
                noise(0.1, clock=6000, volume=0.16, decay=0.03, sample_rate=rate),
            ),
            "die": tone(400, 0.7, end_frequency=60, wave="saw", volume=0.3, decay=0.3, vibrato=0.02,
                        sample_rate=rate),
            "stomp": tone(180, 0.12, end_frequency=70, duty=0.5, volume=0.3, decay=0.05, sample_rate=rate),
            "key": mix(
                tone(660, 0.08, duty=0.5, volume=0.24, sample_rate=rate),
                delay(tone(880, 0.08, duty=0.5, volume=0.24, sample_rate=rate), 0.08, rate),
                delay(tone(1320, 0.22, duty=0.5, volume=0.24, decay=0.1, sample_rate=rate), 0.16, rate),
            ),
            "door": mix(
                noise(0.35, clock=1500, volume=0.35, decay=0.15, seed=11, sample_rate=rate),
                tone(90, 0.3, end_frequency=50, wave="triangle", volume=0.35, decay=0.1, sample_rate=rate),
            ),
            "checkpoint": mix(
                tone(523, 0.09, duty=0.5, volume=0.22, sample_rate=rate),
                delay(tone(659, 0.09, duty=0.5, volume=0.22, sample_rate=rate), 0.09, rate),
                delay(tone(784, 0.09, duty=0.5, volume=0.22, sample_rate=rate), 0.18, rate),
                delay(tone(1047, 0.25, duty=0.5, volume=0.22, decay=0.1, sample_rate=rate), 0.27, rate),
            ),
            "heart": mix(
                tone(523, 0.1, wave="sine", volume=0.35, sample_rate=rate),
                delay(tone(784, 0.22, wave="sine", volume=0.35, decay=0.1, sample_rate=rate), 0.1, rate),
            ),
            "crumble": noise(0.25, clock=2000, volume=0.35, decay=0.08, seed=12, sample_rate=rate),
            "roar": mix(
                tone(90, 0.6, end_frequency=45, wave="saw", volume=0.4, decay=0.3, vibrato=0.05, sample_rate=rate),
                noise(0.4, clock=1200, volume=0.2, decay=0.15, seed=8, sample_rate=rate),
            ),
            "boss_hit": mix(
                tone(160, 0.2, end_frequency=60, wave="square", volume=0.3, decay=0.06, sample_rate=rate),
                noise(0.12, clock=4000, volume=0.25, decay=0.04, seed=6, sample_rate=rate),
            ),
            "boss_die": mix(
                tone(200, 1.2, end_frequency=30, wave="saw", volume=0.4, decay=0.5, vibrato=0.03, sample_rate=rate),
                noise(1.0, clock=2500, volume=0.35, decay=0.3, seed=13, sample_rate=rate),
            ),
            "menu": tone(700, 0.04, duty=0.5, volume=0.2, sample_rate=rate),
            "select": mix(
                tone(600, 0.05, duty=0.25, volume=0.22, sample_rate=rate),
                delay(tone(900, 0.1, duty=0.25, volume=0.22, decay=0.05, sample_rate=rate), 0.05, rate),
            ),
            "floor_clear": mix(*[
                delay(tone(freq, 0.12 if index < 4 else 0.4, duty=0.5, volume=0.22, decay=0.25, sample_rate=rate),
                      index * 0.11, rate)
                for index, freq in enumerate((523, 659, 784, 1047, 1319))
            ]),
        }
        self.music = normalize(render_song(THEME, rate), peak=0.8)
        self.boss_music = normalize(render_song(BOSS_THEME, rate), peak=0.8)
        if self.audio is not None:
            for name, samples in sounds.items():
                self.audio.add(name, samples)


def _brick(brick, hi, mortar, cracked: bool = False, top: bool = False) -> pygame.Surface:
    stone = pygame.Surface((16, 16))
    stone.fill(mortar)
    for row in range(4):
        offset = 4 if row % 2 else 0
        for col in range(-1, 3):
            x = col * 8 + offset
            shade = brick if (row + col) % 3 else _tint(brick, -14)
            _rect(stone, shade, x + 1, row * 4 + 1, 7, 3)
            _rect(stone, _tint(brick, 16), x + 1, row * 4 + 1, 7, 1)
    if cracked:
        for x, y in ((3, 2), (4, 3), (4, 4), (5, 5), (5, 6), (11, 8), (11, 9), (12, 10), (12, 11),
                     (7, 12), (7, 13), (8, 14)):
            stone.set_at((x, y), mortar)
    if top:
        _rect(stone, hi, 0, 0, 16, 1)
    return stone


def _back_wall(back, mortar) -> pygame.Surface:
    wall = pygame.Surface((16, 16))
    wall.fill(mortar)
    _rect(wall, back, 1, 1, 7, 6)
    _rect(wall, _tint(back, -7), 9, 1, 6, 6)
    _rect(wall, _tint(back, -5), 1, 9, 6, 6)
    _rect(wall, back, 9, 9, 6, 6)
    return wall


def _ledge(brick, hi, mortar) -> pygame.Surface:
    ledge = pygame.Surface((16, 16), pygame.SRCALPHA)
    _rect(ledge, hi, 0, 0, 16, 1)
    _rect(ledge, brick, 0, 1, 16, 3)
    _rect(ledge, mortar, 0, 4, 16, 1)
    _rect(ledge, mortar, 2, 5, 2, 3)
    _rect(ledge, mortar, 12, 5, 2, 3)
    return ledge


# --------------------------------------------------------------------- music

def _bars(*lines: str) -> str:
    return " ".join(lines)


THEME = Song(
    112,
    [
        Track(_bars(
            "A4 - C5 - E5 - C5 - A4 - C5 - E5 - - -",   # Am
            "D5 - - C5 - - B4 - C5 - - - - - - -",     # Am
            "F4 - A4 - C5 - A4 - F4 - A4 - C5 - - -",   # F
            "B4 - - G4 - - B4 - D5 - - - - - - -",     # G
            "A4 - C5 - E5 - C5 - A4 - C5 - E5 - - -",   # Am
            "G5 - - F5 - - E5 - D5 - - - C5 - - -",    # Am
            "D5 - F5 - D5 - A4 - D5 - F5 - A5 - - -",   # Dm
            "G#4 - - B4 - - E5 - D5 - B4 - G#4 - - -",  # E
        ), duty=0.25, volume=0.24, decay=0.32),
        Track(_bars(*[
            f"{root} - {fifth} - {root} - {fifth} - {root} - {fifth} - {root} - {fifth} -"
            for root, fifth in (("A2", "E3"), ("A2", "E3"), ("F2", "C3"), ("G2", "D3"),
                                ("A2", "E3"), ("A2", "E3"), ("D3", "A2"), ("E2", "B2"))
        ]), wave="triangle", volume=0.5),
        Track(_bars(*[
            f"{a} {b} {c} {b} " * 4
            for a, b, c in (("A3", "C4", "E4"), ("A3", "C4", "E4"), ("F3", "A3", "C4"), ("G3", "B3", "D4"),
                            ("A3", "C4", "E4"), ("A3", "C4", "E4"), ("D3", "F3", "A3"), ("E3", "G#3", "B3"))
        ]), duty=0.125, volume=0.1, decay=0.09, release=0.01),
        Track(_bars(*["K . H . S . H . K . H K S . H ."] * 7,
                    "K . H . S . H . S . S . S S S S"), wave="drums"),
    ],
)

BOSS_THEME = Song(
    132,
    [
        Track(_bars(
            "A4 - - - A4 - C5 - D#5 - - - D5 - C5 -",   # Am
            "A4 - - - A4 - C5 - E5 - - - D#5 - D5 -",   # Am
            "F4 - - - F4 - G#4 - C5 - - - B4 - G#4 -",  # F
            "E4 - - - E4 - G#4 - B4 - - - D5 - B4 -",   # E
            "A4 - - - A4 - C5 - D#5 - - - D5 - C5 -",   # Am
            "A4 - - - A4 - C5 - E5 - - - G5 - E5 -",    # Am
            "F5 - - - E5 - D5 - C5 - - - B4 - C5 -",    # F
            "E5 - - - D5 - B4 - G#4 - - - B4 - E4 -",   # E
        ), duty=0.25, volume=0.24, decay=0.28),
        Track(_bars(*[
            f"{root} {root} - {root} {root} - {root} {root} - {root} {root} - {root} {root} - {root}"
            for root in ("A2", "A2", "F2", "E2", "A2", "A2", "F2", "E2")
        ]), wave="triangle", volume=0.5),
        Track(_bars(*["K . K . S . K . K . K . S . H H"] * 8), wave="drums"),
    ],
)
