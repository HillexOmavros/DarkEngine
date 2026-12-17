"""Tuning constants for Dungeon Knight. All speeds are pixels per second."""

TITLE = "Dungeon Knight"
VIRTUAL_SIZE = (320, 180)
TILE = 16

# Knight physics
GRAVITY = 900.0
MAX_FALL = 270.0
RUN_SPEED = 92.0
GROUND_ACCEL = 1100.0
GROUND_FRICTION = 1500.0
AIR_ACCEL = 750.0
JUMP_SPEED = 310.0  # about 51px high: clears a 3-tile ledge
JUMP_CUT_SPEED = 130.0  # released early: a quick tap still climbs 2 tiles
DEFORM_TIME = 0.12  # how long a squash or stretch eases back to the normal shape
COYOTE_TIME = 0.1
JUMP_BUFFER = 0.12

# Combat
START_HEARTS = 3
MAX_HEARTS = 5
INVULNERABLE_TIME = 1.2
HURT_LOCK_TIME = 0.3
HURT_KNOCKBACK = (130.0, -170.0)
ATTACK_TIME = 0.2
ATTACK_COOLDOWN = 0.34
STOMP_BOUNCE = -200.0

# Scoring
SCORE_COIN = 10
SCORE_ENEMY = {"slime": 25, "bat": 30, "skeleton": 50, "lord": 500}
SCORE_HEART_LEFT = 100

# Presentation
CAMERA_SMOOTHING = 9.0
CAMERA_DEAD_ZONE = (48.0, 28.0)
BANNER_TIME = 2.5
