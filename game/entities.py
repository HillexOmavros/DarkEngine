"""Everything that lives on a floor: the knight, monsters, items and contraptions.

Each entity owns a physics :class:`Body` (items float instead) and knows how
to update and draw itself. The room feeds them a fixed timestep and a small
API (map, world, particles, audio).
"""

from __future__ import annotations

import math

import pygame

from darkengine import Body, Rect, World
from darkengine.physics import Solid

from . import settings
from .assets import Assets

GOLD = (250, 204, 70)
BONE = (236, 234, 222)
BLOOD = (226, 64, 64)
DUST = (118, 122, 140)


class Room:
    """What entities get to see: the game, the map, the physics world and shared effects.

    A :class:`Room` is the entity-facing side of a floor. The scene that owns
    it subclasses :class:`Room` and implements the hooks below, so entities
    never need to know about cameras, scores or scene changes.
    """

    def __init__(self, game, assets: Assets) -> None:
        self.game = game
        self.assets = assets
        self.audio = game.audio
        self.map = None          # darkengine.tilemap.TileMap
        self.world: World | None = None
        self.particles = None    # darkengine.particles.Particles
        self.player: Player | None = None
        self.enemies: list[Enemy] = []

    def sfx(self, name: str, volume: float = 1.0) -> None:
        if self.audio is not None:
            self.audio.play(name, volume)

    def burst(self, x: float, y: float, count: int, colors, speed=(30, 110), life=(0.25, 0.6),
              gravity: float = 260.0, size: int = 1, angle=(0, 360)) -> None:
        if self.particles is not None:
            self.particles.emit(x, y, count=count, colors=tuple(colors), speed=speed, life=life,
                                gravity=gravity, size=size, angle=angle, spread=(2, 2))

    # hooks for the scene that owns the room
    def shake(self, strength: float, duration: float) -> None:
        """Rattle the camera."""

    def flash(self, key: str) -> None:
        """Show a short message (an i18n key) in the middle of the screen."""

    def snap_camera(self) -> None:
        """Jump the camera to the player (after a respawn)."""

    def enemy_killed(self, enemy: Enemy) -> None:
        """A monster died: award points."""

    def coin_collected(self) -> None:
        """The knight picked up a coin: award points."""

    def floor_cleared(self) -> None:
        """The knight walked through the exit."""

    def player_died(self) -> None:
        """The knight ran out of hearts."""

    def on_lord_defeated(self) -> None:
        """The boss is dead: open the way out."""


class Actor:
    """Something with a hit box and a draw hook."""

    def __init__(self, x: float, y: float, w: float, h: float) -> None:
        self.body = Body.at(x, y, w, h)
        self.facing = 1
        self.remove = False
        self.time = 0.0

    @property
    def rect(self) -> Rect:
        return self.body.rect

    @property
    def x(self) -> float:
        return self.body.rect.center_x

    @property
    def feet(self) -> float:
        return self.body.rect.bottom

    def update(self, dt: float, room: Room) -> None:
        self.body.save_prev()  # the renderer slides between this and the new position
        self.time += dt

    def draw(self, surface: pygame.Surface, view, room: Room) -> None:
        raise NotImplementedError

    def ledge_ahead(self, room: Room) -> bool:
        """True if there is no floor past the edge in front of the actor."""
        size = room.map.tile_size
        ahead = self.rect.x + (self.rect.w + 2 if self.facing > 0 else -2)
        return not room.map.is_solid(int(ahead // size), int((self.rect.bottom + 2) // size))


def _patrol(actor, room: Room, dt: float, speed: float) -> None:
    """Walk and turn at walls and ledges."""
    body = actor.body
    if body.on_wall or (body.on_ground and actor.ledge_ahead(room)):
        actor.facing = -actor.facing
    body.vx = speed * actor.facing
    body.vy = min(body.vy + settings.GRAVITY * dt, settings.MAX_FALL)
    room.world.move(body, dt)


class Enemy(Actor):
    """Base class for monsters: health, touch damage, hurt flash."""

    kind = "slime"
    touch_damage = 1
    size = (12, 10)
    sprite_offset = (0, 0)
    death_sound = "hit"
    stomp_sound = "stomp"

    def __init__(self, x: float, y: float, hp: int) -> None:
        super().__init__(x, y, *self.size)
        self.hp = hp
        self.dead = False
        self.hurt_time = 0.0

    def damage(self, amount: int, room: Room) -> bool:
        """Returns True if this hit killed the monster."""
        if self.dead:
            return False
        self.hp -= amount
        self.hurt_time = 0.15
        if self.hp <= 0:
            self.dead = True
            room.sfx(self.death_sound)
            room.burst(self.x, self.rect.center_y, 18, self.colors(), speed=(40, 130), life=(0.3, 0.7))
            room.enemy_killed(self)
            self.on_killed(room)
            return True
        room.sfx("hit", 0.6)
        room.burst(self.x, self.rect.center_y, 6, self.colors(), speed=(30, 80))
        return False

    def on_killed(self, room: Room) -> None:
        """Hook for monsters that change the room when they die (see :class:`Lord`)."""

    def draw(self, surface, view, room: Room) -> None:
        if self.dead:
            return
        image = room.assets.view(self.sprite(room), self.facing, flash=self.hurt_time > 0.0)
        body = self.body.draw_rect(room.game.alpha)
        surface.blit(image, view.apply(body.x + self.sprite_offset[0],
                                       body.y + self.sprite_offset[1]))

    def colors(self):
        return [BONE]

    def sprite(self, room: Room) -> pygame.Surface:
        raise NotImplementedError


class Slime(Enemy):
    kind = "slime"
    size = (12, 10)
    sprite_offset = (-2, -6)

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, hp=1)

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        self.hurt_time = max(0.0, self.hurt_time - dt)
        if not self.dead:
            _patrol(self, room, dt, 20.0)

    def sprite(self, room: Room) -> pygame.Surface:
        return room.assets.slime[0 if int(self.time * 2.0) % 2 == 0 else 1]

    def colors(self):
        return [(96, 204, 104), (44, 128, 66)]


class Skeleton(Enemy):
    kind = "skeleton"
    size = (10, 15)
    sprite_offset = (-3, -1)

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, hp=2)

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        self.hurt_time = max(0.0, self.hurt_time - dt)
        if self.dead:
            return
        player = room.player
        # charge when the knight is close and roughly on the same level
        if player is not None and abs(player.x - self.x) < 88.0 and abs(player.feet - self.feet) < 24.0:
            self.facing = 1 if player.x > self.x else -1
            self.body.vx = 60.0 * self.facing
            self.body.vy = min(self.body.vy + settings.GRAVITY * dt, settings.MAX_FALL)
            room.world.move(self.body, dt)
        else:
            _patrol(self, room, dt, 24.0)

    def sprite(self, room: Room) -> pygame.Surface:
        return room.assets.skeleton[int(self.time * 6.0) % 2]

    def colors(self):
        return [BONE, (168, 164, 150)]


class Bat(Enemy):
    kind = "bat"
    size = (10, 6)
    sprite_offset = (-3, -5)

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, hp=1)
        self.home = (x, y)

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        self.hurt_time = max(0.0, self.hurt_time - dt)
        if self.dead:
            return
        player = room.player
        if player is None:
            return
        dx = player.x - self.x
        dy = (player.feet - 8.0) - self.rect.center_y
        distance = math.hypot(dx, dy)
        if distance < 84.0:
            self.awake = True
        elif not self.awake or distance > 190.0:
            # asleep: sway gently around the roost
            self.awake = False
            dx = self.home[0] - self.x
            dy = self.home[1] + math.sin(self.time * 2.0) * 3.0 - self.rect.center_y
            distance = math.hypot(dx, dy)
        if distance > 2.0:
            speed = 58.0 if self.awake else 14.0
            self.body.vx = dx / distance * speed
            self.body.vy = dy / distance * speed
        else:
            self.body.vx = self.body.vy = 0.0
        self.facing = 1 if self.body.vx >= 0.0 else -1
        self.body.rect.x += self.body.vx * dt
        self.body.rect.y += self.body.vy * dt

    awake = False

    def sprite(self, room: Room) -> pygame.Surface:
        return room.assets.bat[int(self.time * 9.0) % 2]

    def colors(self):
        return [(132, 92, 176), (76, 48, 112)]


class Lord(Enemy):
    """The Dungeon Lord: a crowned giant skeleton that leaps at the knight."""

    kind = "lord"
    size = (18, 28)
    sprite_offset = (-7, -3)
    death_sound = "boss_die"
    stomp_sound = "boss_hit"

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, hp=10)
        self.touch_damage = 2
        self.jump_timer = 1.4

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        self.hurt_time = max(0.0, self.hurt_time - dt)
        if self.dead:
            return
        body = self.body
        player = room.player
        was_air = not body.on_ground
        fall_speed = body.vy
        if body.on_ground:
            body.vx = 0.0
            self.jump_timer -= dt
            if self.jump_timer <= 0.0 and player is not None and not player.dying:
                self.facing = 1 if player.x > self.x else -1
                enraged = self.hp <= 5
                body.vy = -290.0
                body.vx = (150.0 if enraged else 105.0) * self.facing
                self.jump_timer = 1.5 if enraged else 2.1
                room.sfx("roar", 0.7)
        body.vy = min(body.vy + settings.GRAVITY * dt, settings.MAX_FALL)
        room.world.move(body, dt)
        if was_air and body.on_ground and fall_speed > 160.0:
            room.shake(5.0, 0.3)
            room.sfx("stomp", 0.9)
            room.burst(self.x - 6, self.feet, 5, [DUST], speed=(15, 50), angle=(190, 350), gravity=200)
            room.burst(self.x + 6, self.feet, 5, [DUST], speed=(15, 50), angle=(190, 350), gravity=200)

    def sprite(self, room: Room) -> pygame.Surface:
        return room.assets.lord[int(self.time * 3.0) % 2]

    def colors(self):
        return [GOLD, BONE, (150, 34, 44)]

    def on_killed(self, room: Room) -> None:
        room.on_lord_defeated()

class MovingPlatform(Solid):
    """A stone slab that glides back and forth along its rail, carrying riders.

    The rail is laid out in the map: ``M`` (or ``N`` for a lift) marks the
    start and every ``-`` / ``|`` after it adds one more tile of travel.
    """

    WIDTH = 24
    HEIGHT = 6

    def __init__(self, x: float, y: float, tiles_x: int, tiles_y: int, speed: float = 44.0) -> None:
        self.rect = Rect(x, y, self.WIDTH, self.HEIGHT)
        self.prev = Rect(x, y, self.WIDTH, self.HEIGHT)
        self.dx = 0.0
        self.dy = 0.0
        self.one_way = True
        self.active = True
        # the slab slides from one end of the rail to the other, flush with both ends
        span = (tiles_x + tiles_y) * 16.0
        along = max(0.0, span - (self.WIDTH if tiles_x else self.HEIGHT))
        self.start = (x, y)
        self.travel = (along, 0.0) if tiles_x else (0.0, along)
        self.speed = speed  # at the middle of the run; it eases to a stop at both ends
        self.phase = 0.0

    def update(self, dt: float, room: Room) -> None:
        if self.travel == (0.0, 0.0):
            return
        self.prev = self.rect.copy()
        period = math.pi * (self.travel[0] + self.travel[1]) / self.speed
        self.phase = (self.phase + dt / period) % 1.0
        t = 0.5 - 0.5 * math.cos(self.phase * 2.0 * math.pi)
        new_x = self.start[0] + self.travel[0] * t
        new_y = self.start[1] + self.travel[1] * t
        self.dx = new_x - self.rect.x
        self.dy = new_y - self.rect.y
        self.rect.x = new_x
        self.rect.y = new_y

    def draw(self, surface, view, room: Room) -> None:
        alpha = room.game.alpha
        x = self.prev.x + (self.rect.x - self.prev.x) * alpha
        y = self.prev.y + (self.rect.y - self.prev.y) * alpha
        slab = room.assets.slab
        surface.blit(slab, view.apply(x + self.rect.w / 2 - slab.get_width() / 2, y - 1))


class Pickup(Actor):
    """A floating collectible with no physics."""

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, 10, 10)
        self.base_y = y

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        self.body.rect.y = self.base_y + math.sin(self.time * 3.0) * 1.5
        player = room.player
        if player is not None and not player.dying and self.rect.overlaps(player.rect):
            if self.collect(room):
                self.remove = True

    def collect(self, room: Room) -> bool:
        """Take the item; return False to leave it where it is."""
        raise NotImplementedError


class Coin(Pickup):
    def collect(self, room: Room) -> bool:
        room.player.coins += 1
        room.coin_collected()
        room.sfx("coin", 0.7)
        room.burst(self.x, self.rect.center_y, 6, [GOLD, (255, 236, 120)], speed=(20, 60),
                   gravity=120, life=(0.2, 0.4))
        return True

    def draw(self, surface, view, room: Room) -> None:
        surface.blit(room.assets.coin[int(self.time * 8.0) % 4], view.apply(self.rect.x - 3, self.rect.y - 3))


class Heart(Pickup):
    def collect(self, room: Room) -> bool:
        if not room.player.heal():
            return False  # already at full health: leave it for later
        room.sfx("heart")
        room.burst(self.x, self.rect.center_y, 8, [BLOOD, (255, 236, 120)], speed=(20, 60),
                   gravity=100, life=(0.3, 0.6))
        return True

    def draw(self, surface, view, room: Room) -> None:
        surface.blit(room.assets.heart, view.apply(self.rect.x - 3, self.rect.y - 3))


class Key(Pickup):
    def collect(self, room: Room) -> bool:
        room.player.keys += 1
        room.sfx("key")
        room.flash("hint_key_found")
        room.burst(self.x, self.rect.center_y, 10, [GOLD, (255, 236, 120)], speed=(20, 70),
                   gravity=100, life=(0.3, 0.6))
        return True

    def draw(self, surface, view, room: Room) -> None:
        surface.blit(room.assets.key, view.apply(self.rect.x - 3, self.rect.y - 3))


class Checkpoint(Actor):
    """A brazier that lights up and becomes the respawn point."""

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, 16, 32)
        self.lit = False

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        player = room.player
        if self.lit or player is None or player.dying or not self.rect.overlaps(player.rect):
            return
        self.lit = True
        player.respawn_point = (self.x, self.rect.bottom)
        room.sfx("checkpoint")
        room.flash("hint_checkpoint")
        room.burst(self.x, self.rect.y + 8, 24, [(255, 164, 48), (255, 236, 120)],
                   speed=(20, 80), gravity=-80, life=(0.4, 0.9))

    def draw(self, surface, view, room: Room) -> None:
        frames = room.assets.checkpoint
        image = frames[0] if not self.lit else frames[1 + int(self.time * 5.0) % 2]
        surface.blit(image, view.apply(self.rect.x, self.rect.y))


class ExitDoor(Actor):
    """The way down. Walking into the open doorway clears the floor."""

    def __init__(self, x: float, y: float, locked: bool = False) -> None:
        super().__init__(x, y, 16, 32)
        self.locked = locked

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        player = room.player
        if self.locked or player is None or player.dying:
            return
        if self.rect.overlaps(player.rect):
            room.floor_cleared()

    def draw(self, surface, view, room: Room) -> None:
        frames = room.assets.exit
        image = frames[0] if self.locked else frames[1 + int(self.time * 4.0) % 2]
        surface.blit(image, view.apply(self.rect.x, self.rect.y))


class Player(Actor):
    """The knight. Handles running, jumping, the sword and taking hits."""

    SIZE = (10, 15)
    SPRITE_OFFSET = (-3, -1)

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, *self.SIZE)
        self.hearts = settings.START_HEARTS
        self.coins = 0
        self.keys = 0
        self.respawn_point = (x, y)
        self.dying = False
        self.death_timer = 0.0
        self.invuln = 0.0
        self.hurt_lock = 0.0
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.jumping = False  # a button jump is in flight (so it can still be cut short)
        self.deform = 0.0     # seconds left of the current squash or stretch
        self.deform_target = (1.0, 1.0)
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.attack_kind = 0
        self.attack_hit = False

    def heal(self) -> bool:
        if self.hearts >= settings.MAX_HEARTS:
            return False
        self.hearts += 1
        return True

    def hurt(self, damage: int, room: Room, from_x: float | None = None) -> bool:
        """Take damage. Returns True if the hit landed."""
        if self.invuln > 0.0 or self.dying:
            return False
        self.hearts -= damage
        self.invuln = settings.INVULNERABLE_TIME
        self.hurt_lock = settings.HURT_LOCK_TIME
        self.jumping = False
        room.sfx("hurt")
        room.shake(3.0, 0.25)
        room.burst(self.x, self.rect.center_y, 12, [BLOOD, (150, 34, 44)], speed=(50, 140), life=(0.3, 0.6))
        if from_x is not None:
            direction = 1.0 if from_x < self.x else -1.0  # pushed away from the attacker
            self.body.vx = settings.HURT_KNOCKBACK[0] * direction
            self.body.vy = settings.HURT_KNOCKBACK[1]
        if self.hearts <= 0:
            self.start_death(room)
        return True

    def fall(self, room: Room) -> None:
        """The abyss and crushing walls cost a heart and send the knight back to the brazier."""
        if self.dying:
            return
        self.hearts -= 1
        room.sfx("hurt")
        room.shake(3.0, 0.25)
        if self.hearts <= 0:
            self.hearts = 0
            self.start_death(room)
        else:
            self.respawn(room)

    def respawn(self, room: Room) -> None:
        x, bottom = self.respawn_point
        self.body.rect.center_x = x
        self.body.rect.bottom = bottom
        self.body.save_prev()  # no smear across the map on the respawn frame
        self.body.vx = self.body.vy = 0.0
        self.invuln = 1.0
        self.hurt_lock = 0.0
        self.attack_timer = 0.0
        self.jumping = False
        self.deform = 0.0
        room.snap_camera()

    def bounce(self) -> None:
        """Stomp rebound. It is not a jump, so letting go of the button does not cut it."""
        self.body.vy = settings.STOMP_BOUNCE
        self.jumping = False

    def start_death(self, room: Room) -> None:
        self.dying = True
        self.death_timer = 1.0
        self.body.vx = 0.0
        self.body.vy = -220.0
        room.sfx("die")
        room.shake(4.0, 0.4)

    # ----------------------------------------------------------------- update

    def update(self, dt: float, room: Room) -> None:
        super().update(dt, room)
        body = self.body
        if self.dying:
            self.death_timer -= dt
            body.vy = min(body.vy + settings.GRAVITY * dt, settings.MAX_FALL)
            room.world.move(body, dt)
            if self.death_timer <= 0.0:
                room.player_died()
            return

        input = room.game.input
        self.invuln = max(0.0, self.invuln - dt)
        self.hurt_lock = max(0.0, self.hurt_lock - dt)
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.attack_timer = max(0.0, self.attack_timer - dt)
        self.deform = max(0.0, self.deform - dt)

        # running
        axis = input.axis("left", "right")
        if self.hurt_lock > 0.0:
            pass  # knockback carries the knight
        elif axis:
            accel = settings.GROUND_ACCEL if body.on_ground else settings.AIR_ACCEL
            body.vx = max(-settings.RUN_SPEED, min(settings.RUN_SPEED, body.vx + axis * accel * dt))
            self.facing = axis
        elif body.on_ground:
            friction = settings.GROUND_FRICTION * dt
            body.vx = 0.0 if abs(body.vx) <= friction else body.vx - math.copysign(friction, body.vx)

        # jumping: coyote time, input buffer, variable height
        self.coyote = settings.COYOTE_TIME if body.on_ground else max(0.0, self.coyote - dt)
        if input.pressed("jump"):
            self.jump_buffer = settings.JUMP_BUFFER
        else:
            self.jump_buffer = max(0.0, self.jump_buffer - dt)
        if input.held("down") and self.jump_buffer > 0.0 and body.on_ground and self._on_oneway(room):
            body.drop_timer = 0.2  # drop through the platform instead of jumping
            self.jump_buffer = 0.0
        elif self.jump_buffer > 0.0 and self.coyote > 0.0 and self.hurt_lock <= 0.0:
            body.vy = -settings.JUMP_SPEED
            self.jump_buffer = 0.0
            self.coyote = 0.0
            self.jumping = True
            self._start_deform((0.82, 1.18))  # a stretch upwards
            room.sfx("jump", 0.8)
            room.burst(self.x, body.rect.bottom - 2, 6, [DUST], speed=(15, 45),
                       angle=(200, 340), gravity=120, life=(0.2, 0.4))
        if self.jumping:
            if body.vy >= 0.0:
                self.jumping = False  # past the apex: nothing left to cut
            elif not input.held("jump"):
                # Letting go early makes a shorter jump. The check reads the key itself rather
                # than the "released" flag: releasing and pressing again within one step would
                # otherwise cut the fresh jump.
                body.vy = -settings.JUMP_CUT_SPEED
                self.jumping = False

        # sword
        if input.pressed("attack") and self.attack_cooldown <= 0.0 and self.hurt_lock <= 0.0:
            self.attack_timer = settings.ATTACK_TIME
            self.attack_cooldown = settings.ATTACK_COOLDOWN
            self.attack_hit = False
            self.attack_kind = (self.attack_kind + 1) % 3
            room.sfx("sword", 0.8)

        # physics
        body.vy = min(body.vy + settings.GRAVITY * dt, settings.MAX_FALL)
        was_air = not body.on_ground
        fall_speed = body.vy
        room.world.move(body, dt)
        if was_air and body.on_ground:
            room.sfx("land", 0.5)
            self._start_deform((1.28, 0.72))  # a squash onto the ground
            room.burst(self.x, body.rect.bottom - 1, 4, [DUST], speed=(10, 35),
                       angle=(190, 350), gravity=110, life=(0.15, 0.3))
        if body.crushed or body.rect.top > room.map.pixel_height + 24:
            self.fall(room)

        self._swing(room)

    def _start_deform(self, target: tuple[float, float]) -> None:
        """Begin a squash/stretch that eases back to the normal shape (see :meth:`_deform`)."""
        self.deform = settings.DEFORM_TIME
        self.deform_target = target

    def _deform(self) -> tuple[float, float]:
        """The ``(scale_x, scale_y)`` the knight is drawn with right now."""
        if self.deform <= 0.0:
            return 1.0, 1.0
        k = self.deform / settings.DEFORM_TIME
        target_x, target_y = self.deform_target
        return 1.0 + (target_x - 1.0) * k, 1.0 + (target_y - 1.0) * k

    def _on_oneway(self, room: Room) -> bool:
        body = self.body.rect
        size = room.map.tile_size
        row = int((body.bottom + 1) // size)
        if isinstance(self.body.ground, MovingPlatform):
            return True
        return any(room.map.is_oneway(tx, row)
                   for tx in range(int(body.left // size), int((body.right - 1) // size) + 1))

    def _swing(self, room: Room) -> None:
        """Sword hits: one enemy per swing, plus crumbling... no, just enemies."""
        if self.attack_timer <= 0.0 or self.attack_hit:
            return
        box = self.sword_box()
        for enemy in room.enemies:
            if not enemy.dead and box.overlaps(enemy.rect):
                self.attack_hit = True
                enemy.damage(1, room)
                room.shake(1.5, 0.12)
                room.burst(enemy.rect.center_x - self.facing * 4, enemy.rect.center_y, 5,
                           [(255, 255, 255), (255, 236, 120)], speed=(40, 110), life=(0.1, 0.25))
                break

    def sword_box(self) -> Rect:
        rect = self.body.rect
        top = rect.y + (0 if self.attack_kind == 0 else 3)
        if self.facing > 0:
            return Rect(rect.right - 2, top, 17, 12)
        return Rect(rect.left - 15, top, 17, 12)

    # ------------------------------------------------------------------- draw

    def draw(self, surface, view, room: Room) -> None:
        assets = room.assets
        body = self.body.draw_rect(room.game.alpha)
        if self.dying:
            angle = (1.0 - self.death_timer) * 540.0
            image = pygame.transform.rotate(assets.view(assets.knight_jump, self.facing), angle)
            surface.blit(image, view.apply(body.center_x - image.get_width() / 2,
                                           body.center_y - image.get_height() / 2))
            return
        if self.invuln > 0.0 and int(self.invuln * 16.0) % 2 == 0:
            return  # blinking while invulnerable
        if not self.body.on_ground:
            base = assets.knight_jump
        elif abs(self.body.vx) > 8.0:
            base = assets.knight_run[int(self.time * 12.0) % 3]
        else:
            base = assets.knight_idle
        if self.attack_timer > 0.0:
            progress = 1.0 - self.attack_timer / settings.ATTACK_TIME
            slash = assets.slash[min(2, int(progress * 3))]
            x, y = view.apply(body.x + self.SPRITE_OFFSET[0], body.y + self.SPRITE_OFFSET[1])
            surface.blit(assets.view(assets.knight_idle, self.facing), (x, y))
            # the blade starts 9px into its frame: right at the edge of the body
            surface.blit(assets.view(slash, self.facing), (x + self.facing * 9, y))
            return
        image = assets.view(base, self.facing)
        # anchored to the feet: a squash keeps them planted, a stretch grows upwards
        width, height = image.get_size()
        fx, fy = self._deform()
        if (fx, fy) != (1.0, 1.0):
            width = max(1, round(width * fx))
            height = max(1, round(height * fy))
            image = pygame.transform.scale(image, (width, height))
        surface.blit(image, view.apply(body.center_x - width / 2, body.bottom - height))
